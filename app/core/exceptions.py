from fastapi import HTTPException, status


class InvalidPunchSequenceError(HTTPException):
    def __init__(self, detail: str = "Batimento fora de sequência"):
        super().__init__(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail)


class DuplicatePunchError(HTTPException):
    def __init__(self, punch_type: str):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Batimento '{punch_type}' já registrado hoje",
        )


class WorkDayNotFoundError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_404_NOT_FOUND, detail="Nenhum registro encontrado para hoje")


class UnauthorizedError(HTTPException):
    def __init__(self):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )
