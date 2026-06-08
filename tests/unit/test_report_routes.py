from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.api.routes.report import get_report_service
from app.domain.enums.punch import PunchType
from app.main import app

AUTH_HEADERS = {"X-Internal-Token": "test-internal-token"}


class FakeReportService:
    def get_history(self, discord_id, days):
        assert discord_id == "42"
        assert days == 7
        return [
            SimpleNamespace(
                id=uuid4(),
                date=date(2026, 6, 4),
                entrada=datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                saida_intervalo=None,
                volta_intervalo=None,
                saida_final=datetime(2026, 6, 4, 18, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                expected_return=None,
                work_hours=Decimal("8.67"),
                break_duration=None,
                is_complete=True,
                get_next_expected_punch=lambda: None,
            )
        ]

    def get_summary(self, discord_id, period):
        assert discord_id == "42"
        assert period == "month"
        return {
            "period": "month",
            "total_days": 2,
            "completed_days": 1,
            "open_days": 1,
            "total_work_hours": "8.00",
            "average_completed_day_hours": "8.00",
        }

    def get_monthly_export_days(self, discord_id, year, month):
        assert discord_id == "42"
        assert year == 2026
        assert month == 6
        return [
            SimpleNamespace(
                id=uuid4(),
                date=date(2026, 6, 4),
                entrada=datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                saida_intervalo=None,
                volta_intervalo=None,
                saida_final=datetime(2026, 6, 4, 18, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                expected_return=None,
                work_hours=Decimal("8.67"),
                break_duration=None,
                is_complete=True,
                get_next_expected_punch=lambda: None,
            )
        ]


def test_get_history_returns_recent_work_days():
    app.dependency_overrides[get_report_service] = lambda: FakeReportService()
    client = TestClient(app)

    response = client.get(
        "/api/v1/report/history",
        params={"discord_id": "42", "days": 7},
        headers=AUTH_HEADERS,
    )

    app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["days"][0]["date"] == "2026-06-04"
    assert body["days"][0]["work_hours"] == "8.67"


def test_get_summary_returns_monthly_totals():
    app.dependency_overrides[get_report_service] = lambda: FakeReportService()
    client = TestClient(app)

    response = client.get(
        "/api/v1/report/summary",
        params={"discord_id": "42", "period": "month"},
        headers=AUTH_HEADERS,
    )

    app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["open_days"] == 1


def test_get_monthly_export_returns_xlsx_file():
    app.dependency_overrides[get_report_service] = lambda: FakeReportService()
    client = TestClient(app)

    response = client.get(
        "/api/v1/report/export/monthly",
        params={"discord_id": "42", "year": 2026, "month": 6},
        headers=AUTH_HEADERS,
    )

    app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert response.content.startswith(b"PK")
