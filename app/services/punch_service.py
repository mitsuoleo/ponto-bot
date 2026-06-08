from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

from app.core.exceptions import InvalidPunchSequenceError, WorkDayNotFoundError
from app.domain.enums.punch import PunchSource, PunchType

SAO_PAULO_TZ = ZoneInfo("America/Sao_Paulo")


@dataclass
class PunchResult:
    user: object
    work_day: object
    punch: object
    next_expected_punch: PunchType | None


@dataclass
class TodayResult:
    user: object | None
    work_day: object | None
    next_expected_punch: PunchType | None


class PunchService:
    def __init__(self, user_repository, work_day_repository, reminder_service=None, now_provider=None):
        self.user_repository = user_repository
        self.work_day_repository = work_day_repository
        self.reminder_service = reminder_service
        self.now_provider = now_provider or self._now

    def register_next_punch(
        self,
        discord_id: str,
        username: str,
        source: PunchSource = PunchSource.DISCORD,
    ) -> PunchResult:
        now = self.now_provider().astimezone(SAO_PAULO_TZ)
        user = self._get_or_create_user(discord_id, username)
        work_day = self._get_or_create_work_day(user.id, now)
        punch_type = work_day.get_next_expected_punch()

        if punch_type is None:
            raise InvalidPunchSequenceError("Dia de trabalho ja esta completo")

        setattr(work_day, punch_type.value, now)
        self._update_calculated_fields(work_day, punch_type)
        punch = self.work_day_repository.add_punch_record(
            work_day=work_day,
            user_id=user.id,
            punch_type=punch_type,
            timestamp=now,
            source=source,
        )
        self.work_day_repository.save(work_day)
        if self.reminder_service is not None:
            self.reminder_service.handle_punch_registered(user, work_day, punch_type)

        return PunchResult(
            user=user,
            work_day=work_day,
            punch=punch,
            next_expected_punch=work_day.get_next_expected_punch(),
        )

    def get_today(self, discord_id: str) -> TodayResult:
        now = self.now_provider().astimezone(SAO_PAULO_TZ)
        user = self.user_repository.get_by_discord_id(discord_id)
        if user is None:
            return TodayResult(
                user=None,
                work_day=None,
                next_expected_punch=PunchType.ENTRADA,
            )

        work_day = self.work_day_repository.get_by_user_and_date(user.id, now.date())
        if work_day is None:
            return TodayResult(
                user=user,
                work_day=None,
                next_expected_punch=PunchType.ENTRADA,
            )

        return TodayResult(
            user=user,
            work_day=work_day,
            next_expected_punch=work_day.get_next_expected_punch(),
        )

    def get_history(self, discord_id: str, days: int = 7) -> list:
        now = self.now_provider().astimezone(SAO_PAULO_TZ)
        user = self.user_repository.get_by_discord_id(discord_id)
        if user is None:
            return []

        end_date = now.date()
        start_date = end_date - timedelta(days=max(days - 1, 0))
        return self.work_day_repository.list_by_user_between_dates(user.id, start_date, end_date)

    def get_summary(self, discord_id: str, period: str) -> dict:
        now = self.now_provider().astimezone(SAO_PAULO_TZ)
        user = self.user_repository.get_by_discord_id(discord_id)
        if user is None:
            return self._empty_summary(period)

        if period == "week":
            start_date = now.date() - timedelta(days=now.weekday())
        else:
            period = "month"
            start_date = now.date().replace(day=1)

        days = self.work_day_repository.list_by_user_between_dates(user.id, start_date, now.date())
        completed = [day for day in days if day.is_complete]
        open_days = [day for day in days if not day.is_complete]
        total_hours = sum((Decimal(str(day.work_hours)) for day in completed if day.work_hours is not None), Decimal("0"))
        average = total_hours / len(completed) if completed else Decimal("0")

        return {
            "period": period,
            "total_days": len(days),
            "completed_days": len(completed),
            "open_days": len(open_days),
            "total_work_hours": total_hours.quantize(Decimal("0.01")),
            "average_completed_day_hours": average.quantize(Decimal("0.01")),
        }

    def get_monthly_export_days(self, discord_id: str, year: int, month: int) -> list:
        user = self.user_repository.get_by_discord_id(discord_id)
        if user is None:
            return []

        start_date = datetime(year, month, 1, tzinfo=SAO_PAULO_TZ).date()
        if month == 12:
            end_date = datetime(year + 1, 1, 1, tzinfo=SAO_PAULO_TZ).date() - timedelta(days=1)
        else:
            end_date = datetime(year, month + 1, 1, tzinfo=SAO_PAULO_TZ).date() - timedelta(days=1)
        return self.work_day_repository.list_by_user_between_dates(user.id, start_date, end_date)

    def correct_punch(self, discord_id: str, punch_type: PunchType, timestamp: datetime) -> PunchResult:
        timestamp = timestamp.astimezone(SAO_PAULO_TZ)
        user = self.user_repository.get_by_discord_id(discord_id)
        if user is None:
            raise WorkDayNotFoundError()

        work_day = self.work_day_repository.get_by_user_and_date(user.id, timestamp.date())
        if work_day is None:
            raise WorkDayNotFoundError()

        punch = self.work_day_repository.get_record_by_work_day_and_type(work_day, punch_type)
        if punch is None:
            raise InvalidPunchSequenceError("Batida nao encontrada para correcao")

        punch.original_timestamp = punch.timestamp
        punch.timestamp = timestamp
        setattr(work_day, punch_type.value, timestamp)
        self._recalculate_day(work_day)
        self.work_day_repository.save(work_day)

        return PunchResult(
            user=user,
            work_day=work_day,
            punch=punch,
            next_expected_punch=work_day.get_next_expected_punch(),
        )

    @staticmethod
    def _now() -> datetime:
        return datetime.now(tz=SAO_PAULO_TZ)

    def _get_or_create_user(self, discord_id: str, username: str):
        user = self.user_repository.get_by_discord_id(discord_id)
        if user is not None:
            return user
        return self.user_repository.create_discord_user(discord_id, username)

    def _get_or_create_work_day(self, user_id, now: datetime):
        work_day = self.work_day_repository.get_by_user_and_date(user_id, now.date())
        if work_day is not None:
            return work_day
        return self.work_day_repository.create(user_id, now.date())

    @staticmethod
    def _update_calculated_fields(work_day, punch_type: PunchType) -> None:
        if punch_type == PunchType.SAIDA_INTERVALO:
            work_day.expected_return = work_day.get_expected_return_time()

        if punch_type == PunchType.VOLTA_INTERVALO:
            break_seconds = work_day.calculate_break_duration_seconds()
            if break_seconds is not None:
                work_day.break_duration = Decimal(str(round(break_seconds / 60, 2)))

        if punch_type == PunchType.SAIDA_FINAL:
            work_hours = work_day.calculate_work_hours()
            if work_hours is not None:
                work_day.work_hours = Decimal(str(work_hours))
            work_day.is_complete = True

    @staticmethod
    def _recalculate_day(work_day) -> None:
        work_day.expected_return = work_day.get_expected_return_time()

        break_seconds = work_day.calculate_break_duration_seconds()
        work_day.break_duration = (
            Decimal(str(round(break_seconds / 60, 2))) if break_seconds is not None else None
        )

        work_hours = work_day.calculate_work_hours()
        work_day.work_hours = Decimal(str(work_hours)) if work_hours is not None else None
        work_day.is_complete = work_day.get_next_expected_punch() is None

    @staticmethod
    def _empty_summary(period: str) -> dict:
        return {
            "period": period,
            "total_days": 0,
            "completed_days": 0,
            "open_days": 0,
            "total_work_hours": Decimal("0.00"),
            "average_completed_day_hours": Decimal("0.00"),
        }
