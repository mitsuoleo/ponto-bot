from enum import Enum


class PunchType(str, Enum):
    ENTRADA = "entrada"
    SAIDA_INTERVALO = "saida_intervalo"
    VOLTA_INTERVALO = "volta_intervalo"
    SAIDA_FINAL = "saida_final"


# Ordem válida de batimentos — usada pela validação de sequência (RN01)
PUNCH_SEQUENCE = [
    PunchType.ENTRADA,
    PunchType.SAIDA_INTERVALO,
    PunchType.VOLTA_INTERVALO,
    PunchType.SAIDA_FINAL,
]


class UserRole(str, Enum):
    ADMIN = "admin"
    USER = "user"


class PunchSource(str, Enum):
    DISCORD = "discord"
    WEB = "web"
