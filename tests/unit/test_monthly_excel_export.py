from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

from openpyxl import load_workbook

from app.services.monthly_excel_exporter import build_monthly_workbook


def test_monthly_excel_export_contains_work_day_rows():
    content = build_monthly_workbook(
        [
            SimpleNamespace(
                date=date(2026, 6, 4),
                entrada=datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                saida_intervalo=datetime(2026, 6, 4, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                volta_intervalo=datetime(2026, 6, 4, 12, 20, tzinfo=ZoneInfo("America/Sao_Paulo")),
                saida_final=datetime(2026, 6, 4, 18, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                break_duration=Decimal("20.00"),
                work_hours=Decimal("8.67"),
                is_complete=True,
            )
        ],
        year=2026,
        month=6,
    )

    workbook = load_workbook(filename=content)
    sheet = workbook.active

    assert sheet["A1"].value == "Relatorio mensal - 06/2026"
    assert sheet["A3"].value == "Data"
    assert sheet["A4"].value == "2026-06-04"
    assert sheet["H4"].value == 8.67
    assert sheet["I4"].value == "Completo"
