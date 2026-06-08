from enum import Enum


class ReminderType(str, Enum):
    BREAK_RETURN = "break_return"
    END_OF_DAY = "end_of_day"


class ReminderStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    CANCELLED = "cancelled"
