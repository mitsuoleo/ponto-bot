from datetime import date, datetime

from sqlalchemy.orm import Session

from app.domain.enums.punch import PunchSource, PunchType
from app.domain.models.punch_record import PunchRecord
from app.domain.models.work_day import WorkDay


class WorkDayRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_user_and_date(self, user_id, work_date: date) -> WorkDay | None:
        return (
            self.db.query(WorkDay)
            .filter(WorkDay.user_id == user_id, WorkDay.date == work_date)
            .first()
        )

    def list_by_user_between_dates(self, user_id, start_date: date, end_date: date) -> list[WorkDay]:
        return (
            self.db.query(WorkDay)
            .filter(
                WorkDay.user_id == user_id,
                WorkDay.date >= start_date,
                WorkDay.date <= end_date,
            )
            .order_by(WorkDay.date.desc())
            .all()
        )

    def get_record_by_work_day_and_type(
        self,
        work_day: WorkDay,
        punch_type: PunchType,
    ) -> PunchRecord | None:
        return (
            self.db.query(PunchRecord)
            .filter(PunchRecord.work_day_id == work_day.id, PunchRecord.type == punch_type)
            .first()
        )

    def create(self, user_id, work_date: date) -> WorkDay:
        work_day = WorkDay(user_id=user_id, date=work_date)
        self.db.add(work_day)
        self.db.flush()
        return work_day

    def add_punch_record(
        self,
        work_day: WorkDay,
        user_id,
        punch_type: PunchType,
        timestamp: datetime,
        source: PunchSource,
    ) -> PunchRecord:
        punch = PunchRecord(
            work_day_id=work_day.id,
            user_id=user_id,
            type=punch_type,
            timestamp=timestamp,
            source=source,
        )
        self.db.add(punch)
        self.db.flush()
        return punch

    def save(self, work_day: WorkDay) -> WorkDay:
        self.db.add(work_day)
        self.db.flush()
        self.db.commit()
        self.db.refresh(work_day)
        return work_day
