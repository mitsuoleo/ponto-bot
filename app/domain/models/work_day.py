import uuid
from datetime import datetime, timedelta, date
from typing import Optional

from sqlalchemy import Column, Boolean, Date, DateTime, Numeric, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.infrastructure.database.base import Base
from app.domain.enums.punch import PunchType, PUNCH_SEQUENCE


class WorkDay(Base):
    __tablename__ = "work_days"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_work_days_user_date"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False)

    entrada = Column(DateTime(timezone=True), nullable=True)
    saida_intervalo = Column(DateTime(timezone=True), nullable=True)
    volta_intervalo = Column(DateTime(timezone=True), nullable=True)
    saida_final = Column(DateTime(timezone=True), nullable=True)

    work_hours = Column(Numeric(4, 2), nullable=True)
    break_duration = Column(Numeric(4, 2), nullable=True)
    expected_return = Column(DateTime(timezone=True), nullable=True)

    is_complete = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="work_days")
    punch_records = relationship("PunchRecord", back_populates="work_day", cascade="all, delete-orphan")

    def get_next_expected_punch(self) -> Optional[PunchType]:
        """Retorna o próximo batimento esperado na sequência (RN01)."""
        for punch_type in PUNCH_SEQUENCE:
            if getattr(self, punch_type.value) is None:
                return punch_type
        return None  # dia completo

    def is_punch_allowed(self, punch_type: PunchType) -> bool:
        """Valida se o batimento pode ser registrado agora (RN01, RN02, RN03)."""
        # RN03: não permite duplicata
        if getattr(self, punch_type.value) is not None:
            return False
        # RN01/RN02: deve ser o próximo da sequência
        return self.get_next_expected_punch() == punch_type

    def get_expected_return_time(self) -> Optional[datetime]:
        """Calcula horário previsto de volta do intervalo (RN08: +20 min)."""
        if self.saida_intervalo is None:
            return None
        return self.saida_intervalo + timedelta(minutes=20)

    def calculate_work_hours(self) -> Optional[float]:
        """Calcula horas trabalhadas descontando intervalo (RN04)."""
        if not all([self.entrada, self.saida_final]):
            return None
        total = (self.saida_final - self.entrada).total_seconds()
        break_secs = self.calculate_break_duration_seconds() or 0
        return round((total - break_secs) / 3600, 2)

    def calculate_break_duration_seconds(self) -> Optional[float]:
        """Calcula duração real do intervalo em segundos (RN05)."""
        if not all([self.saida_intervalo, self.volta_intervalo]):
            return None
        return (self.volta_intervalo - self.saida_intervalo).total_seconds()

    def to_dict(self) -> dict:
        return {
            "id": str(self.id),
            "date": self.date.isoformat(),
            "entrada": self.entrada.isoformat() if self.entrada else None,
            "saida_intervalo": self.saida_intervalo.isoformat() if self.saida_intervalo else None,
            "expected_return": self.get_expected_return_time().isoformat() if self.get_expected_return_time() else None,
            "volta_intervalo": self.volta_intervalo.isoformat() if self.volta_intervalo else None,
            "saida_final": self.saida_final.isoformat() if self.saida_final else None,
            "work_hours": float(self.work_hours) if self.work_hours else None,
            "is_complete": self.is_complete,
        }
