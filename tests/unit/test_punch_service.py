from datetime import datetime
from decimal import Decimal
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from app.core.exceptions import InvalidPunchSequenceError
from app.domain.enums.punch import PunchType
from app.services.punch_service import PunchService


class FakeUser:
    def __init__(self, discord_id: str, username: str):
        self.id = uuid4()
        self.discord_id = discord_id
        self.username = username


class FakeWorkDay:
    def __init__(self, user_id, work_date):
        self.id = uuid4()
        self.user_id = user_id
        self.date = work_date
        self.entrada = None
        self.saida_intervalo = None
        self.volta_intervalo = None
        self.saida_final = None
        self.work_hours = None
        self.break_duration = None
        self.expected_return = None
        self.is_complete = False
        self.punch_records = []

    def get_next_expected_punch(self):
        for punch_type in (
            PunchType.ENTRADA,
            PunchType.SAIDA_INTERVALO,
            PunchType.VOLTA_INTERVALO,
            PunchType.SAIDA_FINAL,
        ):
            if getattr(self, punch_type.value) is None:
                return punch_type
        return None

    def calculate_work_hours(self):
        if not self.entrada or not self.saida_final:
            return None
        break_seconds = 0
        break_duration = self.calculate_break_duration_seconds()
        if break_duration is not None:
            break_seconds = break_duration
        total_seconds = (self.saida_final - self.entrada).total_seconds()
        return round((total_seconds - break_seconds) / 3600, 2)

    def calculate_break_duration_seconds(self):
        if not self.saida_intervalo or not self.volta_intervalo:
            return None
        return (self.volta_intervalo - self.saida_intervalo).total_seconds()

    def get_expected_return_time(self):
        if self.saida_intervalo is None:
            return None
        return self.saida_intervalo.replace(minute=self.saida_intervalo.minute + 20)


class FakePunchRecord:
    def __init__(self, work_day_id, user_id, punch_type, timestamp, source):
        self.id = uuid4()
        self.work_day_id = work_day_id
        self.user_id = user_id
        self.type = punch_type
        self.timestamp = timestamp
        self.source = source


class FakeUserRepository:
    def __init__(self):
        self.users = {}

    def get_by_discord_id(self, discord_id):
        return self.users.get(discord_id)

    def create_discord_user(self, discord_id, username):
        user = FakeUser(discord_id=discord_id, username=username)
        self.users[discord_id] = user
        return user


class FakeWorkDayRepository:
    def __init__(self):
        self.days = {}
        self.records = []

    def get_by_user_and_date(self, user_id, work_date):
        return self.days.get((user_id, work_date))

    def create(self, user_id, work_date):
        work_day = FakeWorkDay(user_id=user_id, work_date=work_date)
        self.days[(user_id, work_date)] = work_day
        return work_day

    def add_punch_record(self, work_day, user_id, punch_type, timestamp, source):
        record = FakePunchRecord(work_day.id, user_id, punch_type, timestamp, source)
        self.records.append(record)
        work_day.punch_records.append(record)
        return record

    def save(self, work_day):
        return work_day

    def list_by_user_between_dates(self, user_id, start_date, end_date):
        return [
            day
            for (stored_user_id, work_date), day in self.days.items()
            if stored_user_id == user_id and start_date <= work_date <= end_date
        ]

    def get_record_by_work_day_and_type(self, work_day, punch_type):
        for record in work_day.punch_records:
            if record.type == punch_type:
                return record
        return None


class FakeReminderService:
    def __init__(self):
        self.calls = []

    def handle_punch_registered(self, user, work_day, punch_type):
        self.calls.append((user.discord_id, work_day.date, punch_type))


def make_service(now, reminder_service=None):
    user_repository = FakeUserRepository()
    work_day_repository = FakeWorkDayRepository()
    service = PunchService(
        user_repository=user_repository,
        work_day_repository=work_day_repository,
        reminder_service=reminder_service,
        now_provider=lambda: now,
    )
    return service, user_repository, work_day_repository


def test_first_punch_creates_user_and_work_day():
    now = datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service, user_repository, work_day_repository = make_service(now)

    result = service.register_next_punch(discord_id="42", username="Ana")

    assert user_repository.get_by_discord_id("42").username == "Ana"
    assert result.punch.type == PunchType.ENTRADA
    assert result.work_day.entrada == now
    assert result.work_day.date.isoformat() == "2026-06-04"
    assert result.next_expected_punch == PunchType.SAIDA_INTERVALO
    assert len(work_day_repository.records) == 1


def test_consecutive_punches_follow_the_expected_sequence():
    first_now = datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service, _, _ = make_service(first_now)

    assert service.register_next_punch("42", "Ana").punch.type == PunchType.ENTRADA

    service.now_provider = lambda: datetime(2026, 6, 4, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    assert service.register_next_punch("42", "Ana").punch.type == PunchType.SAIDA_INTERVALO

    service.now_provider = lambda: datetime(2026, 6, 4, 12, 20, tzinfo=ZoneInfo("America/Sao_Paulo"))
    assert service.register_next_punch("42", "Ana").punch.type == PunchType.VOLTA_INTERVALO

    service.now_provider = lambda: datetime(2026, 6, 4, 18, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    result = service.register_next_punch("42", "Ana")

    assert result.punch.type == PunchType.SAIDA_FINAL
    assert result.work_day.is_complete is True
    assert result.work_day.work_hours == Decimal("8.67")
    assert result.next_expected_punch is None


def test_fifth_punch_on_same_day_is_rejected():
    now = datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service, _, _ = make_service(now)

    service.register_next_punch("42", "Ana")
    service.now_provider = lambda: datetime(2026, 6, 4, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service.register_next_punch("42", "Ana")
    service.now_provider = lambda: datetime(2026, 6, 4, 12, 20, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service.register_next_punch("42", "Ana")
    service.now_provider = lambda: datetime(2026, 6, 4, 18, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service.register_next_punch("42", "Ana")

    with pytest.raises(InvalidPunchSequenceError):
        service.register_next_punch("42", "Ana")


def test_today_for_unknown_user_returns_initial_state():
    now = datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service, _, _ = make_service(now)

    result = service.get_today("unknown")

    assert result.user is None
    assert result.work_day is None
    assert result.next_expected_punch == PunchType.ENTRADA


def test_history_returns_days_for_user_in_date_range():
    now = datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service, _, _ = make_service(now)
    service.register_next_punch("42", "Ana")

    history = service.get_history("42", days=7)

    assert len(history) == 1
    assert history[0].date.isoformat() == "2026-06-04"


def test_correct_punch_updates_timestamp_and_recalculates_day():
    now = datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service, _, _ = make_service(now)
    service.register_next_punch("42", "Ana")

    corrected = datetime(2026, 6, 4, 9, 5, tzinfo=ZoneInfo("America/Sao_Paulo"))
    result = service.correct_punch("42", PunchType.ENTRADA, corrected)

    assert result.work_day.entrada == corrected
    assert result.punch.original_timestamp == now
    assert result.punch.timestamp == corrected


def test_summary_counts_completed_open_and_total_hours():
    now = datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service, user_repository, work_day_repository = make_service(now)
    user = user_repository.create_discord_user("42", "Ana")
    complete_day = work_day_repository.create(user.id, now.date())
    complete_day.entrada = datetime(2026, 6, 4, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    complete_day.saida_final = datetime(2026, 6, 4, 18, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    complete_day.work_hours = Decimal("8.00")
    complete_day.is_complete = True
    open_day = work_day_repository.create(user.id, datetime(2026, 6, 3).date())
    open_day.entrada = datetime(2026, 6, 3, 9, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

    summary = service.get_summary("42", "month")

    assert summary["total_days"] == 2
    assert summary["completed_days"] == 1
    assert summary["open_days"] == 1
    assert summary["total_work_hours"] == Decimal("8.00")
    assert summary["average_completed_day_hours"] == Decimal("8.00")


def test_register_next_punch_notifies_reminder_service_for_each_punch():
    now = datetime(2026, 6, 4, 8, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    reminder_service = FakeReminderService()
    service, _, _ = make_service(now, reminder_service=reminder_service)

    service.register_next_punch("42", "Ana")
    service.now_provider = lambda: datetime(2026, 6, 4, 12, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service.register_next_punch("42", "Ana")
    service.now_provider = lambda: datetime(2026, 6, 4, 12, 20, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service.register_next_punch("42", "Ana")
    service.now_provider = lambda: datetime(2026, 6, 4, 14, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
    service.register_next_punch("42", "Ana")

    assert [call[2] for call in reminder_service.calls] == [
        PunchType.ENTRADA,
        PunchType.SAIDA_INTERVALO,
        PunchType.VOLTA_INTERVALO,
        PunchType.SAIDA_FINAL,
    ]
