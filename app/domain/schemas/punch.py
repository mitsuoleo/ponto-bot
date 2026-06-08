from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.domain.enums.punch import PunchSource, PunchType


class PunchRequest(BaseModel):
    discord_id: str = Field(..., min_length=1, max_length=32)
    username: str = Field(..., min_length=1, max_length=100)
    source: PunchSource = PunchSource.DISCORD


class PunchRecordResponse(BaseModel):
    id: str
    type: PunchType
    timestamp: datetime
    source: PunchSource


class WorkDayResponse(BaseModel):
    id: str
    date: date
    entrada: datetime | None
    saida_intervalo: datetime | None
    volta_intervalo: datetime | None
    saida_final: datetime | None
    expected_return: datetime | None
    work_hours: Decimal | None
    break_duration: Decimal | None
    is_complete: bool
    next_expected_punch: PunchType | None


class PunchResponse(BaseModel):
    user_id: str
    work_day: WorkDayResponse
    punch: PunchRecordResponse
    next_expected_punch: PunchType | None


class TodayPunchResponse(BaseModel):
    user_id: str | None
    work_day: WorkDayResponse | None
    next_expected_punch: PunchType | None


class PunchCorrectionRequest(BaseModel):
    discord_id: str = Field(..., min_length=1, max_length=32)
    punch_type: PunchType
    timestamp: datetime


class HistoryResponse(BaseModel):
    days: list[WorkDayResponse]


class SummaryResponse(BaseModel):
    period: str
    total_days: int
    completed_days: int
    open_days: int
    total_work_hours: Decimal
    average_completed_day_hours: Decimal
