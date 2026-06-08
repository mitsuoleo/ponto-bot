from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.domain.schemas.reminder import DueRemindersResponse, ReminderResponse
from app.infrastructure.database.session import get_db
from app.repositories.reminder_repository import ReminderRepository
from app.services.reminder_service import ReminderService

router = APIRouter()


def get_reminder_service(db: Session = Depends(get_db)) -> ReminderService:
    return ReminderService(ReminderRepository(db))


@router.get("/due", response_model=DueRemindersResponse)
def get_due_reminders(service: ReminderService = Depends(get_reminder_service)):
    return DueRemindersResponse(
        reminders=[
            ReminderResponse(
                id=reminder.id,
                discord_id=reminder.discord_id,
                type=reminder.type,
                status=reminder.status,
                due_at=reminder.due_at,
            )
            for reminder in service.list_due()
        ]
    )


@router.post("/{reminder_id}/sent", status_code=status.HTTP_204_NO_CONTENT)
def mark_reminder_sent(reminder_id: UUID, service: ReminderService = Depends(get_reminder_service)):
    service.mark_sent(reminder_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{reminder_id}/cancelled", status_code=status.HTTP_204_NO_CONTENT)
def mark_reminder_cancelled(reminder_id: UUID, service: ReminderService = Depends(get_reminder_service)):
    service.mark_cancelled(reminder_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
