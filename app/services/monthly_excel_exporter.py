from io import BytesIO
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo

SAO_PAULO_TZ = ZoneInfo("America/Sao_Paulo")


def build_monthly_workbook(days: list, year: int, month: int) -> BytesIO:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Relatorio"

    sheet["A1"] = f"Relatorio mensal - {month:02d}/{year}"
    sheet["A1"].font = Font(bold=True, size=14)

    headers = [
        "Data",
        "Entrada",
        "Saida intervalo",
        "Volta intervalo",
        "Saida final",
        "Intervalo (min)",
        "Horas trabalhadas",
        "Horas decimais",
        "Status",
    ]
    sheet.append([])
    sheet.append(headers)

    for day in sorted(days, key=lambda item: item.date):
        sheet.append(
            [
                day.date.isoformat(),
                _format_time(day.entrada),
                _format_time(day.saida_intervalo),
                _format_time(day.volta_intervalo),
                _format_time(day.saida_final),
                float(day.break_duration) if day.break_duration is not None else None,
                _format_decimal_hours(day.work_hours) if day.work_hours is not None else None,
                float(day.work_hours) if day.work_hours is not None else None,
                "Completo" if day.is_complete else "Em aberto",
            ]
        )

    header_fill = PatternFill("solid", fgColor="1F4E78")
    for cell in sheet[3]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill

    if sheet.max_row >= 4:
        table = Table(displayName="RelatorioMensal", ref=f"A3:I{sheet.max_row}")
        table.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
        sheet.add_table(table)

    widths = [14, 12, 16, 16, 12, 16, 18, 15, 12]
    for index, width in enumerate(widths, start=1):
        sheet.column_dimensions[chr(64 + index)].width = width

    sheet.freeze_panes = "A4"

    output = BytesIO()
    workbook.save(output)
    output.seek(0)
    return output


def _format_time(value) -> str | None:
    if value is None:
        return None
    return value.astimezone(SAO_PAULO_TZ).strftime("%H:%M")


def _format_decimal_hours(value) -> str:
    total_minutes = round(float(value) * 60)
    hours, minutes = divmod(total_minutes, 60)
    return f"{hours}h{minutes:02d}"
