from datetime import date, datetime
from types import SimpleNamespace
from uuid import uuid4
from zoneinfo import ZoneInfo

from app.domain.enums.punch import PunchType
from app.domain.enums.reminder import ReminderStatus, ReminderType
from app.services.reminder_service import ReminderService


class FakeReminderRepository:
    def __init__(self):
        self.upserts = []
        self.cancelled = []
        self.due = []
        self.sent = []

    def upsert_pending(self, discord_id, reminder_type, due_at, work_day_id=None):
        self.upserts.append((discord_id, reminder_type, due_at, work_day_id))
        return SimpleNamespace(
            id=uuid4(),
            discord_id=discord_id,
            type=reminder_type,
            status=ReminderStatus.PENDING,
            due_at=due_at,
            work_day_id=work_day_id,
        )

    def cancel_pending(self, discord_id, reminder_type):
        self.cancelled.append((discord_id, reminder_type))

    def list_due(self, now):
        return self.due

    def mark_sent(self, reminder_id, sent_at):
        self.sent.append((reminder_id, sent_at))

    def mark_cancelled(self, reminder_id):
        self.cancelled.append((reminder_id, None))


def make_user():
    return SimpleNamespace(discord_id="42")


def make_work_day():
    return SimpleNamespace(
        id=uuid4(),
        date=date(2026, 6, 7),
        expected_return=datetime(2026, 6, 7, 12, 20, tzinfo=ZoneInfo("America/Sao_Paulo")),
    )


def test_entrada_schedules_end_of_day_reminder_for_14h():
    repository = FakeReminderRepository()
    service = ReminderService(repository)

    service.handle_punch_registered(make_user(), make_work_day(), PunchType.ENTRADA)

    assert repository.upserts[0][0] == "42"
    assert repository.upserts[0][1] == ReminderType.END_OF_DAY
    assert repository.upserts[0][2] == datetime(2026, 6, 7, 14, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))


def test_saida_intervalo_schedules_break_return_reminder():
    repository = FakeReminderRepository()
    service = ReminderService(repository)

    service.handle_punch_registered(make_user(), make_work_day(), PunchType.SAIDA_INTERVALO)

    assert repository.upserts[0][1] == ReminderType.BREAK_RETURN
    assert repository.upserts[0][2] == datetime(2026, 6, 7, 12, 20, tzinfo=ZoneInfo("America/Sao_Paulo"))


def test_volta_intervalo_cancels_break_return_reminder():
    repository = FakeReminderRepository()
    service = ReminderService(repository)

    service.handle_punch_registered(make_user(), make_work_day(), PunchType.VOLTA_INTERVALO)

    assert repository.cancelled == [("42", ReminderType.BREAK_RETURN)]


def test_saida_final_cancels_end_of_day_reminder():
    repository = FakeReminderRepository()
    service = ReminderService(repository)

    service.handle_punch_registered(make_user(), make_work_day(), PunchType.SAIDA_FINAL)

    assert repository.cancelled == [("42", ReminderType.END_OF_DAY)]
