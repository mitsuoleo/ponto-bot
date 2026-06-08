from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.domain.enums.reminder import ReminderStatus, ReminderType
from app.domain.models.reminder import Reminder


class ReminderRepository:
    def __init__(self, db: Session):
        self.db = db

    def upsert_pending(
        self,
        discord_id: str,
        reminder_type: ReminderType,
        due_at: datetime,
        work_day_id=None,
    ) -> Reminder:
        self.cancel_pending(discord_id, reminder_type)
        reminder = Reminder(
            discord_id=discord_id,
            type=reminder_type,
            status=ReminderStatus.PENDING,
            due_at=due_at,
            work_day_id=work_day_id,
        )
        self.db.add(reminder)
        self.db.flush()
        self.db.commit()
        self.db.refresh(reminder)
        return reminder

    def cancel_pending(self, discord_id: str, reminder_type: ReminderType) -> None:
        reminders = (
            self.db.query(Reminder)
            .filter(
                Reminder.discord_id == discord_id,
                Reminder.type == reminder_type,
                Reminder.status == ReminderStatus.PENDING,
            )
            .all()
        )
        for reminder in reminders:
            reminder.status = ReminderStatus.CANCELLED
        if reminders:
            self.db.commit()

    def list_due(self, now: datetime) -> list[Reminder]:
        return (
            self.db.query(Reminder)
            .filter(
                Reminder.status == ReminderStatus.PENDING,
                Reminder.due_at <= now,
            )
            .order_by(Reminder.due_at.asc())
            .all()
        )

    def mark_sent(self, reminder_id: UUID, sent_at: datetime) -> None:
        reminder = self.db.get(Reminder, reminder_id)
        if reminder is None:
            return
        reminder.status = ReminderStatus.SENT
        reminder.sent_at = sent_at
        self.db.commit()

    def mark_cancelled(self, reminder_id: UUID) -> None:
        reminder = self.db.get(Reminder, reminder_id)
        if reminder is None:
            return
        reminder.status = ReminderStatus.CANCELLED
        self.db.commit()
