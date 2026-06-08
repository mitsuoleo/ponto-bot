from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.api.routes.reminders import get_reminder_service
from app.domain.enums.reminder import ReminderStatus, ReminderType
from app.main import app

AUTH_HEADERS = {"X-Internal-Token": "test-internal-token"}


class FakeReminderService:
    def __init__(self):
        self.marked_sent = []
        self.marked_cancelled = []

    def list_due(self):
        return [
            SimpleNamespace(
                id=uuid4(),
                discord_id="42",
                type=ReminderType.END_OF_DAY,
                status=ReminderStatus.PENDING,
                due_at=datetime(2026, 6, 7, 14, 0, tzinfo=ZoneInfo("America/Sao_Paulo")),
            )
        ]

    def mark_sent(self, reminder_id):
        self.marked_sent.append(reminder_id)

    def mark_cancelled(self, reminder_id):
        self.marked_cancelled.append(reminder_id)


def test_get_due_reminders_returns_pending_due_items():
    service = FakeReminderService()
    app.dependency_overrides[get_reminder_service] = lambda: service
    client = TestClient(app)

    response = client.get("/api/v1/reminders/due", headers=AUTH_HEADERS)

    app.dependency_overrides.clear()

    assert response.status_code == 200
    body = response.json()
    assert body["reminders"][0]["discord_id"] == "42"
    assert body["reminders"][0]["type"] == "end_of_day"


def test_mark_reminder_sent_returns_no_content():
    service = FakeReminderService()
    app.dependency_overrides[get_reminder_service] = lambda: service
    client = TestClient(app)
    reminder_id = uuid4()

    response = client.post(f"/api/v1/reminders/{reminder_id}/sent", headers=AUTH_HEADERS)

    app.dependency_overrides.clear()

    assert response.status_code == 204
    assert service.marked_sent == [reminder_id]
