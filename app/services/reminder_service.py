from datetime import datetime, time
from uuid import UUID
from zoneinfo import ZoneInfo

from app.core.config import settings
from app.domain.enums.punch import PunchType
from app.domain.enums.reminder import ReminderType

SAO_PAULO_TZ = ZoneInfo("America/Sao_Paulo")


class ReminderService:
    def __init__(self, reminder_repository, now_provider=None):
        self.reminder_repository = reminder_repository
        self.now_provider = now_provider or (lambda: datetime.now(tz=SAO_PAULO_TZ))

    def handle_punch_registered(self, user, work_day, punch_type: PunchType) -> None:
        if punch_type == PunchType.ENTRADA:
            self.reminder_repository.upsert_pending(
                discord_id=user.discord_id,
                reminder_type=ReminderType.END_OF_DAY,
                due_at=self._end_of_day_due_at(work_day.date),
                work_day_id=work_day.id,
            )
            return

        if punch_type == PunchType.SAIDA_INTERVALO and work_day.expected_return is not None:
            self.reminder_repository.upsert_pending(
                discord_id=user.discord_id,
                reminder_type=ReminderType.BREAK_RETURN,
                due_at=work_day.expected_return,
                work_day_id=work_day.id,
            )
            return

        if punch_type == PunchType.VOLTA_INTERVALO:
            self.reminder_repository.cancel_pending(user.discord_id, ReminderType.BREAK_RETURN)
            return

        if punch_type == PunchType.SAIDA_FINAL:
            self.reminder_repository.cancel_pending(user.discord_id, ReminderType.END_OF_DAY)

    def list_due(self):
        return self.reminder_repository.list_due(self.now_provider())

    def mark_sent(self, reminder_id: UUID) -> None:
        self.reminder_repository.mark_sent(reminder_id, self.now_provider())

    def mark_cancelled(self, reminder_id: UUID) -> None:
        self.reminder_repository.mark_cancelled(reminder_id)

    @staticmethod
    def _end_of_day_due_at(work_date) -> datetime:
        hour, minute = [int(part) for part in settings.END_OF_DAY_REMINDER_TIME.split(":", 1)]
        return datetime.combine(work_date, time(hour=hour, minute=minute), tzinfo=SAO_PAULO_TZ)
