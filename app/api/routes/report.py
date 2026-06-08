from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.routes.punch import _work_day_response
from app.domain.schemas.punch import HistoryResponse, SummaryResponse
from app.infrastructure.database.session import get_db
from app.repositories.user_repository import UserRepository
from app.repositories.work_day_repository import WorkDayRepository
from app.services.monthly_excel_exporter import build_monthly_workbook
from app.services.punch_service import PunchService

router = APIRouter()


def get_report_service(db: Session = Depends(get_db)) -> PunchService:
    return PunchService(
        user_repository=UserRepository(db),
        work_day_repository=WorkDayRepository(db),
    )


@router.get("/history", response_model=HistoryResponse)
def get_history(
    discord_id: str = Query(..., min_length=1, max_length=32),
    days: int = Query(7, ge=1, le=31),
    service: PunchService = Depends(get_report_service),
):
    return HistoryResponse(days=[_work_day_response(day) for day in service.get_history(discord_id, days)])


@router.get("/summary", response_model=SummaryResponse)
def get_summary(
    discord_id: str = Query(..., min_length=1, max_length=32),
    period: str = Query("week", pattern="^(week|month)$"),
    service: PunchService = Depends(get_report_service),
):
    return SummaryResponse(**service.get_summary(discord_id, period))


@router.get("/export/monthly")
def export_monthly(
    discord_id: str = Query(..., min_length=1, max_length=32),
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    service: PunchService = Depends(get_report_service),
):
    workbook = build_monthly_workbook(
        service.get_monthly_export_days(discord_id, year, month),
        year=year,
        month=month,
    )
    filename = f"pontobot-{year}-{month:02d}.xlsx"
    return StreamingResponse(
        workbook,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
