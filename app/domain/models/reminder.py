import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, Enum as SAEnum, String
from sqlalchemy.dialects.postgresql import UUID

from app.domain.enums.reminder import ReminderStatus, ReminderType
from app.infrastructure.database.base import Base


class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    discord_id = Column(String(32), nullable=False, index=True)
    type = Column(SAEnum(ReminderType), nullable=False, index=True)
    status = Column(SAEnum(ReminderStatus), nullable=False, default=ReminderStatus.PENDING, index=True)
    due_at = Column(DateTime(timezone=True), nullable=False, index=True)
    work_day_id = Column(UUID(as_uuid=True), nullable=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
