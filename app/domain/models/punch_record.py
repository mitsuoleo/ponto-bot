import uuid
from datetime import datetime

from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.infrastructure.database.base import Base
from app.domain.enums.punch import PunchType, PunchSource


class PunchRecord(Base):
    __tablename__ = "punch_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    work_day_id = Column(UUID(as_uuid=True), ForeignKey("work_days.id"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)

    type = Column(SAEnum(PunchType), nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    source = Column(SAEnum(PunchSource), nullable=False, default=PunchSource.DISCORD)

    corrected_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    original_timestamp = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)

    work_day = relationship("WorkDay", back_populates="punch_records")

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "type": self.type.value,
            "timestamp": self.timestamp.isoformat(),
            "source": self.source.value,
            "corrected": self.corrected_by is not None,
        }
