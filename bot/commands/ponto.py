import time
from io import BytesIO
from datetime import datetime
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands

from app.core.config import settings
from bot.services.ponto_api import PontoApiClient, PontoApiError


SAO_PAULO_TZ = ZoneInfo("America/Sao_Paulo")

PUNCH_LABELS = {
    "entrada": "Entrada",
    "saida_intervalo": "Saída para intervalo",
    "volta_intervalo": "Volta do intervalo",
    "saida_final": "Saída final",
}

NEXT_PUNCH_LABELS = {
    "entrada": "entrada",
    "saida_intervalo": "saída para intervalo",
    "volta_intervalo": "volta do intervalo",
    "saida_final": "saída final",
}

PUNCH_CHOICES = [
    app_commands.Choice(name="Entrada", value="entrada"),
    app_commands.Choice(name="Saída para intervalo", value="saida_intervalo"),
    app_commands.Choice(name="Volta do intervalo", value="volta_intervalo"),
    app_commands.Choice(name="Saída final", value="saida_final"),
]

PERIOD_CHOICES = [
    app_commands.Choice(name="Semana", value="week"),
    app_commands.Choice(name="Mês", value="month"),
]


class PontoCooldown:
    def __init__(self, seconds: int = 10, now_provider=time.monotonic):
        self.seconds = seconds
        self.now_provider = now_provider
        self.last_by_user: dict[str, float] = {}

    def check_and_mark(self, user_id: str) -> bool:
        now = self.now_provider()
        last = self.last_by_user.get(user_id)
        if last is not None and now - last < self.seconds:
            return True
        self.last_by_user[user_id] = now
        return False


def format_ponto_success(payload: dict) -> str:
    punch = payload["punch"]
    punch_type = punch["type"]
    timestamp = _parse_timestamp(punch["timestamp"])
    label = PUNCH_LABELS.get(punch_type, punch_type)
    message = f"{label} registrada às {timestamp:%H:%M}."
    interval_message = _format_interval_guidance(punch_type, timestamp, payload.get("work_day", {}))
    if interval_message:
        message = f"{message} {interval_message}"

    next_punch = payload.get("next_expected_punch")
    if next_punch is None:
        work_hours = payload.get("work_day", {}).get("work_hours")
        if work_hours is not None:
            return f"{message} Dia completo: {_format_decimal_hours(work_hours)} trabalhadas."
        return f"{message} Dia de trabalho completo."

    next_label = NEXT_PUNCH_LABELS.get(next_punch, next_punch)
    return f"{message} Próxima batida: {next_label}."


def format_today(payload: dict) -> str:
    work_day = payload.get("work_day")
    next_punch = payload.get("next_expected_punch")
    next_label = NEXT_PUNCH_LABELS.get(next_punch, next_punch)

    if work_day is None:
        return f"Nenhuma batida registrada hoje. Próxima batida: {next_label}."

    lines = ["Ponto de hoje:"]
    for key in ("entrada", "saida_intervalo", "volta_intervalo", "saida_final"):
        label = PUNCH_LABELS[key]
        value = work_day.get(key)
        if value is not None:
            lines.append(f"{label}: {_format_time(value)}")

    if work_day.get("work_hours") is not None:
        lines.append(f"Total: {_format_decimal_hours(work_day['work_hours'])} trabalhadas")

    if next_punch is None:
        lines.append("Dia completo.")
    else:
        lines.append(f"Próxima batida: {next_label}")

    return "\n".join(lines)


def format_history(payload: dict) -> str:
    days = payload.get("days", [])
    if not days:
        return "Nenhum histórico encontrado nos últimos dias."

    lines = ["Histórico recente:"]
    for day in days:
        date_label = datetime.fromisoformat(day["date"]).strftime("%d/%m")
        entrada = _format_time(day["entrada"]) if day.get("entrada") else "--"
        saida = _format_time(day["saida_final"]) if day.get("saida_final") else "--"
        total = _format_decimal_hours(day["work_hours"]) if day.get("work_hours") is not None else "em aberto"
        lines.append(f"{date_label}: {entrada} - {saida}, {total} trabalhadas.")
    return "\n".join(lines)


def format_summary(payload: dict) -> str:
    period_label = "semana" if payload["period"] == "week" else "mês"
    lines = [
        f"Resumo do {period_label}:",
        f"Total: {_format_decimal_hours(payload['total_work_hours'])}",
        f"Dias registrados: {payload['total_days']}",
        f"Dias completos: {payload['completed_days']}",
        f"Dias em aberto: {payload['open_days']}",
        f"Média por dia completo: {_format_decimal_hours(payload['average_completed_day_hours'])}",
    ]
    return "\n".join(lines)


def is_admin_user(discord_id: str) -> bool:
    admin_ids = {item.strip() for item in settings.ADMIN_DISCORD_IDS.split(",") if item.strip()}
    return discord_id in admin_ids


def parse_correction_time(horario: str, now_provider=None) -> str:
    parts = horario.strip().split(":")
    if len(parts) != 2 or not all(part.isdigit() for part in parts):
        raise ValueError("Use o formato HH:MM, por exemplo 09:05.")

    hour = int(parts[0])
    minute = int(parts[1])
    if hour < 0 or hour > 23 or minute < 0 or minute > 59:
        raise ValueError("Use o formato HH:MM, por exemplo 09:05.")

    now_provider = now_provider or (lambda: datetime.now(tz=SAO_PAULO_TZ))
    now = now_provider()
    if isinstance(now, str):
        now = datetime.fromisoformat(now.replace("Z", "+00:00"))
    now = now.astimezone(SAO_PAULO_TZ)
    corrected = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return corrected.isoformat()


def parse_admin_correction_datetime(data: str, horario: str) -> str:
    try:
        day, month, year = [int(part) for part in data.strip().split("/")]
        parts = horario.strip().split(":")
        if len(parts) != 2 or not all(part.isdigit() for part in parts):
            raise ValueError
        hour = int(parts[0])
        minute = int(parts[1])
        corrected = datetime(year, month, day, hour, minute, tzinfo=SAO_PAULO_TZ)
    except ValueError as error:
        raise ValueError("Use a data no formato DD/MM/AAAA e horario no formato HH:MM.") from error

    return corrected.isoformat()


def _format_time(timestamp: str) -> str:
    return _parse_timestamp(timestamp).strftime("%H:%M")


def _format_decimal_hours(value) -> str:
    total_minutes = round(float(value) * 60)
    hours, minutes = divmod(total_minutes, 60)
    return f"{hours}h{minutes:02d}"


def _parse_timestamp(timestamp: str) -> datetime:
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(SAO_PAULO_TZ)


def _format_interval_guidance(punch_type: str, timestamp: datetime, work_day: dict) -> str | None:
    expected_return = work_day.get("expected_return")
    if expected_return is None:
        return None

    expected = _parse_timestamp(expected_return)
    if punch_type == "saida_intervalo":
        return f"Volta prevista: {expected:%H:%M}."

    if punch_type != "volta_intervalo":
        return None

    delta_seconds = (timestamp - expected).total_seconds()
    if delta_seconds == 0:
        return "Intervalo: no horário."

    minutes = int((abs(delta_seconds) + 30) // 60)
    label = "minuto" if minutes == 1 else "minutos"
    status = "atrasado" if delta_seconds > 0 else "adiantado"
    return f"Intervalo: {minutes} {label} {status}."


class PontoCog(commands.Cog):
    admin = app_commands.Group(name="admin", description="Comandos administrativos")

    def __init__(
        self,
        bot: commands.Bot,
        api_client: PontoApiClient | None = None,
    ):
        self.bot = bot
        self.api_client = api_client or PontoApiClient(settings.API_BASE_URL, settings.INTERNAL_API_TOKEN)
        self.cooldown = PontoCooldown()

    @app_commands.command(name="ponto", description="Registra a proxima batida de ponto")
    async def ponto(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        user_id = str(interaction.user.id)

        if self.cooldown.check_and_mark(user_id):
            await interaction.followup.send(
                "Aguarde alguns segundos antes de registrar outra batida.",
                ephemeral=True,
            )
            return

        try:
            payload = await self.api_client.register_punch(
                discord_id=user_id,
                username=interaction.user.display_name,
            )
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(format_ponto_success(payload), ephemeral=True)

    @app_commands.command(name="hoje", description="Mostra o ponto registrado hoje")
    async def hoje(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)

        try:
            payload = await self.api_client.get_today(discord_id=str(interaction.user.id))
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(format_today(payload), ephemeral=True)

    @app_commands.command(name="historico", description="Mostra o historico recente de ponto")
    async def historico(self, interaction: discord.Interaction, dias: app_commands.Range[int, 1, 31] = 7):
        await interaction.response.defer(ephemeral=True)

        try:
            payload = await self.api_client.get_history(discord_id=str(interaction.user.id), days=dias)
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(format_history(payload), ephemeral=True)

    @app_commands.command(name="meu_id", description="Mostra seu ID do Discord")
    async def meu_id(self, interaction: discord.Interaction):
        await interaction.response.send_message(f"Seu ID do Discord: {interaction.user.id}", ephemeral=True)

    @app_commands.command(name="resumo", description="Mostra o resumo da semana ou do mes")
    @app_commands.choices(periodo=PERIOD_CHOICES)
    async def resumo(
        self,
        interaction: discord.Interaction,
        periodo: app_commands.Choice[str],
    ):
        await interaction.response.defer(ephemeral=True)

        try:
            payload = await self.api_client.get_summary(
                discord_id=str(interaction.user.id),
                period=periodo.value,
            )
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(format_summary(payload), ephemeral=True)

    @app_commands.command(name="exportar", description="Exporta o relatorio mensal em Excel")
    async def exportar(
        self,
        interaction: discord.Interaction,
        mes: app_commands.Range[int, 1, 12],
        ano: app_commands.Range[int, 2000, 2100],
    ):
        await interaction.response.defer(ephemeral=True)

        try:
            filename, content = await self.api_client.export_monthly(
                discord_id=str(interaction.user.id),
                year=ano,
                month=mes,
            )
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(
            "Relatorio mensal gerado.",
            file=discord.File(BytesIO(content), filename=filename),
            ephemeral=True,
        )

    @app_commands.command(name="corrigir", description="Corrige uma batida do proprio dia")
    @app_commands.choices(tipo=PUNCH_CHOICES)
    @app_commands.describe(horario="Horario no formato HH:MM, exemplo: 09:05")
    async def corrigir(
        self,
        interaction: discord.Interaction,
        tipo: app_commands.Choice[str],
        horario: str,
    ):
        await interaction.response.defer(ephemeral=True)

        try:
            timestamp = parse_correction_time(horario)
            payload = await self.api_client.correct_punch(
                discord_id=str(interaction.user.id),
                punch_type=tipo.value,
                timestamp=timestamp,
            )
        except ValueError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(f"Correção registrada. {format_today(payload)}", ephemeral=True)

    async def _require_admin(self, interaction: discord.Interaction) -> bool:
        if is_admin_user(str(interaction.user.id)):
            return True
        await interaction.followup.send(
            f"Voce nao tem permissao para usar comandos administrativos. ID detectado: {interaction.user.id}",
            ephemeral=True,
        )
        return False

    @admin.command(name="hoje", description="Mostra o ponto de um usuario hoje")
    async def admin_hoje(self, interaction: discord.Interaction, usuario: discord.User):
        await interaction.response.defer(ephemeral=True)
        if not await self._require_admin(interaction):
            return

        try:
            payload = await self.api_client.get_today(discord_id=str(usuario.id))
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(f"{usuario.display_name}\n{format_today(payload)}", ephemeral=True)

    @admin.command(name="resumo", description="Mostra resumo de um usuario")
    @app_commands.choices(periodo=PERIOD_CHOICES)
    async def admin_resumo(
        self,
        interaction: discord.Interaction,
        usuario: discord.User,
        periodo: app_commands.Choice[str],
    ):
        await interaction.response.defer(ephemeral=True)
        if not await self._require_admin(interaction):
            return

        try:
            payload = await self.api_client.get_summary(discord_id=str(usuario.id), period=periodo.value)
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(f"{usuario.display_name}\n{format_summary(payload)}", ephemeral=True)

    @admin.command(name="corrigir", description="Corrige uma batida de outro usuario")
    @app_commands.choices(tipo=PUNCH_CHOICES)
    @app_commands.describe(data="Data no formato DD/MM/AAAA", horario="Horario no formato HH:MM")
    async def admin_corrigir(
        self,
        interaction: discord.Interaction,
        usuario: discord.User,
        tipo: app_commands.Choice[str],
        data: str,
        horario: str,
    ):
        await interaction.response.defer(ephemeral=True)
        if not await self._require_admin(interaction):
            return

        try:
            timestamp = parse_admin_correction_datetime(data, horario)
            payload = await self.api_client.correct_punch(
                discord_id=str(usuario.id),
                punch_type=tipo.value,
                timestamp=timestamp,
            )
        except ValueError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(
            f"Correcao registrada para {usuario.display_name}. {format_today(payload)}",
            ephemeral=True,
        )

    @admin.command(name="exportar", description="Exporta relatorio mensal de um usuario")
    async def admin_exportar(
        self,
        interaction: discord.Interaction,
        usuario: discord.User,
        mes: app_commands.Range[int, 1, 12],
        ano: app_commands.Range[int, 2000, 2100],
    ):
        await interaction.response.defer(ephemeral=True)
        if not await self._require_admin(interaction):
            return

        try:
            filename, content = await self.api_client.export_monthly(
                discord_id=str(usuario.id),
                year=ano,
                month=mes,
            )
        except PontoApiError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return

        await interaction.followup.send(
            f"Relatorio mensal de {usuario.display_name} gerado.",
            file=discord.File(BytesIO(content), filename=filename),
            ephemeral=True,
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(PontoCog(bot))
