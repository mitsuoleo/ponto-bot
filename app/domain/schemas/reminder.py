from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.domain.enums.reminder import ReminderStatus, ReminderType


class ReminderResponse(BaseModel):
    id: UUID
    discord_id: str
    type: ReminderType
    status: ReminderStatus
    due_at: datetime


class DueRemindersResponse(BaseModel):
    reminders: list[ReminderResponse]
