from datetime import date, datetime
from decimal import Decimal
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.api.routes.punch import get_punch_service
from app.domain.enums.punch import PunchSource, PunchType
from app.main import app

AUTH_HEADERS = {"X-Internal-Token": "test-internal-token"}


class FakePunchService:
    def register_next_punch(self, discord_id, username, source=PunchSource.DISCORD):
        assert discord_id == "42"
        assert username == "Ana"
        return SimpleNamespace(
            user=SimpleNamespace(id=uuid4()),
            work_day=SimpleNamespace(
                id=uuid4(),
                date=date(2026, 6, 4),
                entrada=datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                saida_intervalo=None,
                volta_intervalo=None,
                saida_final=None,
                expected_return=None,
                work_hours=None,
                break_duration=None,
                is_complete=False,
                get_next_expected_punch=lambda: PunchType.SAIDA_INTERVALO,
            ),
            punch=SimpleNamespace(
                id=uuid4(),
                type=PunchType.ENTRADA,
                timestamp=datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                source=source,
            ),
            next_expected_punch=PunchType.SAIDA_INTERVALO,
        )

    def get_today(self, discord_id):
        assert discord_id == "42"
        return SimpleNamespace(
            user=SimpleNamespace(id=uuid4()),
            work_day=SimpleNamespace(
                id=uuid4(),
                date=date(2026, 6, 4),
                entrada=datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
                saida_intervalo=None,
                volta_intervalo=None,
                saida_final=None,
                expected_return=None,
                work_hours=Decimal("0"),
                break_duration=None,
                is_complete=False,
                get_next_expected_punch=lambda: PunchType.SAIDA_INTERVALO,
            ),
            next_expected_punch=PunchType.SAIDA_INTERVALO,
        )

    def correct_punch(self, discord_id, punch_type, timestamp):
        assert discord_id == "42"
        assert punch_type == PunchType.ENTRADA
        return SimpleNamespace(
            user=SimpleNamespace(id=uuid4()),
            work_day=SimpleNamespace(
                id=uuid4(),
                date=date(2026, 6, 4),
                entrada=timestamp,
                saida_intervalo=None,
                volta_intervalo=None,
                saida_final=None,
                expected_return=None,
                work_hours=None,
                break_duration=None,
                is_complete=False,
                get_next_expected_punch=lambda: PunchType.SAIDA_INTERVALO,
            ),
            punch=SimpleNamespace(
                id=uuid4(),
                type=PunchType.ENTRADA,
                timestamp=timestamp,
                source=PunchSource.DISCORD,
            ),
            next_expected_punch=PunchType.SAIDA_INTERVALO,
        )


def test_post_punch_registers_next_punch():
    app.dependency_overrides[get_punch_service] = lambda: FakePunchService()
    client = TestClient(app)

    response = client.post(
        "/api/v1/punch/",
        json={"discord_id": "42", "username": "Ana"},
        headers=AUTH_HEADERS,
    )

    app.dependency_overrides.clear()

    assert response.status_code == 201
    body = response.json()
    assert body["punch"]["type"] == "entrada"
    assert body["next_expected_punch"] == "saida_intervalo"
    assert body["work_day"]["date"] == "2026-06-04"


def test_get_today_returns_current_day_state():
    app.dependency_overrides[get_punch_service] = lambda: FakePunchService()
    client = TestClient(app)

    response = client.get("/api/v1/punch/today", params={"discord_id": "42"}, headers=AUTH_HEADERS)

    app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["next_expected_punch"] == "saida_intervalo"
    assert body["work_day"]["entrada"].startswith("2026-06-04T09:00:00")


def test_patch_correct_punch_updates_a_registered_punch():
    app.dependency_overrides[get_punch_service] = lambda: FakePunchService()
    client = TestClient(app)

    response = client.patch(
        "/api/v1/punch/correct",
        json={
            "discord_id": "42",
            "punch_type": "entrada",
            "timestamp": "2026-06-04T09:05:00-03:00",
        },
        headers=AUTH_HEADERS,
    )

    app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json()["work_day"]["entrada"].startswith("2026-06-04T09:05:00")
