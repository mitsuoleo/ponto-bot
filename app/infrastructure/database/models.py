from app.infrastructure.database.base import Base

# Importar todos os models aqui para o Alembic detectar automaticamente
from app.domain.models.user import User
from app.domain.models.work_day import WorkDay
from app.domain.models.punch_record import PunchRecord
from app.domain.models.reminder import Reminder
