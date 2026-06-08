from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.domain.schemas.punch import (
    PunchCorrectionRequest,
    PunchRecordResponse,
    PunchRequest,
    PunchResponse,
    TodayPunchResponse,
    WorkDayResponse,
)
from app.infrastructure.database.session import get_db
from app.repositories.user_repository import UserRepository
from app.repositories.reminder_repository import ReminderRepository
from app.repositories.work_day_repository import WorkDayRepository
from app.services.reminder_service import ReminderService
from app.services.punch_service import PunchService

router = APIRouter()


def get_punch_service(db: Session = Depends(get_db)) -> PunchService:
    return PunchService(
        user_repository=UserRepository(db),
        work_day_repository=WorkDayRepository(db),
        reminder_service=ReminderService(ReminderRepository(db)),
    )


@router.post("/", response_model=PunchResponse, status_code=status.HTTP_201_CREATED)
def register_punch(
    payload: PunchRequest,
    service: PunchService = Depends(get_punch_service),
):
    result = service.register_next_punch(
        discord_id=payload.discord_id,
        username=payload.username,
        source=payload.source,
    )
    return _punch_response(result)


@router.get("/today", response_model=TodayPunchResponse)
def get_today_punch(
    discord_id: str = Query(..., min_length=1, max_length=32),
    service: PunchService = Depends(get_punch_service),
):
    result = service.get_today(discord_id)
    return TodayPunchResponse(
        user_id=str(result.user.id) if result.user else None,
        work_day=_work_day_response(result.work_day) if result.work_day else None,
        next_expected_punch=result.next_expected_punch,
    )


@router.patch("/correct", response_model=PunchResponse)
def correct_punch(
    payload: PunchCorrectionRequest,
    service: PunchService = Depends(get_punch_service),
):
    result = service.correct_punch(
        discord_id=payload.discord_id,
        punch_type=payload.punch_type,
        timestamp=payload.timestamp,
    )
    return _punch_response(result)


def _punch_response(result) -> PunchResponse:
    return PunchResponse(
        user_id=str(result.user.id),
        work_day=_work_day_response(result.work_day),
        punch=PunchRecordResponse(
            id=str(result.punch.id),
            type=result.punch.type,
            timestamp=result.punch.timestamp,
            source=result.punch.source,
        ),
        next_expected_punch=result.next_expected_punch,
    )


def _work_day_response(work_day) -> WorkDayResponse:
    return WorkDayResponse(
        id=str(work_day.id),
        date=work_day.date,
        entrada=work_day.entrada,
        saida_intervalo=work_day.saida_intervalo,
        volta_intervalo=work_day.volta_intervalo,
        saida_final=work_day.saida_final,
        expected_return=work_day.expected_return,
        work_hours=work_day.work_hours,
        break_duration=work_day.break_duration,
        is_complete=work_day.is_complete,
        next_expected_punch=work_day.get_next_expected_punch(),
    )
