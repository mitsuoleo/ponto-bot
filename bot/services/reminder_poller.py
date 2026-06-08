import asyncio

from bot.services.break_reminder import BREAK_REMINDER_MESSAGE
from bot.services.ponto_api import PontoApiClient, PontoApiError

END_OF_DAY_REMINDER_MESSAGE = "Você ainda não registrou a saída final. Registre /ponto para encerrar o dia."


class ReminderPoller:
    def __init__(
        self,
        bot,
        api_client: PontoApiClient,
        interval_seconds: int = 60,
        sleep=asyncio.sleep,
    ):
        self.bot = bot
        self.api_client = api_client
        self.interval_seconds = interval_seconds
        self.sleep = sleep
        self._task: asyncio.Task | None = None

    def start(self) -> asyncio.Task:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self.run_forever())
        return self._task

    async def run_forever(self) -> None:
        while True:
            await self.poll_once()
            await self.sleep(self.interval_seconds)

    async def poll_once(self) -> None:
        try:
            payload = await self.api_client.list_due_reminders()
        except PontoApiError:
            return

        for reminder in payload.get("reminders", []):
            await self._handle_reminder(reminder)

    async def _handle_reminder(self, reminder: dict) -> None:
        reminder_id = reminder["id"]
        discord_id = reminder["discord_id"]
        reminder_type = reminder["type"]

        try:
            today = await self.api_client.get_today(discord_id)
            message = self._message_if_applicable(reminder_type, today.get("next_expected_punch"))
            if message is None:
                await self.api_client.mark_reminder_cancelled(reminder_id)
                return

            user = await self.bot.fetch_user(int(discord_id))
            await user.send(message)
            await self.api_client.mark_reminder_sent(reminder_id)
        except Exception:
            return

    @staticmethod
    def _message_if_applicable(reminder_type: str, next_expected_punch: str | None) -> str | None:
        if reminder_type == "break_return":
            return BREAK_REMINDER_MESSAGE if next_expected_punch == "volta_intervalo" else None

        if reminder_type == "end_of_day":
            if next_expected_punch is None or next_expected_punch == "entrada":
                return None
            return END_OF_DAY_REMINDER_MESSAGE

        return None
