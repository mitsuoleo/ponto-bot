from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.routes import auth, punch, reminders, report
from app.api.dependencies import require_internal_token

app = FastAPI(
    title="PontoBot API",
    description="API de registro de ponto pessoal via Discord",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
app.include_router(
    punch.router,
    prefix="/api/v1/punch",
    tags=["punch"],
    dependencies=[Depends(require_internal_token)],
)
app.include_router(
    report.router,
    prefix="/api/v1/report",
    tags=["report"],
    dependencies=[Depends(require_internal_token)],
)
app.include_router(
    reminders.router,
    prefix="/api/v1/reminders",
    tags=["reminders"],
    dependencies=[Depends(require_internal_token)],
)


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok"}
