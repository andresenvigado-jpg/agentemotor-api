import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.config import settings
from app.db.session import create_all_tables
from app.scheduler.setup import create_scheduler
from app.api.v1 import router as api_router

# ── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level   = logging.DEBUG if settings.DEBUG else logging.INFO,
    format  = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt = "%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("agentemotor")


# ── Lifespan — arranque y apagado limpio ─────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ARRANQUE
    logger.info("Iniciando %s v%s...", settings.APP_NAME, settings.APP_VERSION)

    # Crear tablas en SQLite si no existen
    await create_all_tables()
    logger.info("Base de datos SQLite lista.")

    # Iniciar scheduler
    scheduler = create_scheduler()
    scheduler.start()
    app.state.scheduler = scheduler
    logger.info("Scheduler iniciado.")

    yield  # la aplicación corre aquí

    # APAGADO
    scheduler.shutdown(wait=False)
    logger.info("Scheduler detenido. Aplicación cerrada.")


# ── Instancia FastAPI ─────────────────────────────────────────────────────────
app = FastAPI(
    title       = settings.APP_NAME,
    version     = settings.APP_VERSION,
    description = (
        "API de gestión de pólizas de seguros para asesores independientes. "
        "Implementa la ventana regulatoria colombiana de 30 días para renovación "
        "sin pérdida de historial del cliente."
    ),
    lifespan    = lifespan,
    docs_url    = "/docs",
    redoc_url   = "/redoc",
)


# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins     = ["*"],   # ajustar en producción al dominio del frontend
    allow_credentials = True,
    allow_methods     = ["*"],
    allow_headers     = ["*"],
)


# ── Manejador global de errores ───────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Error no controlado en %s: %s", request.url, exc, exc_info=True)
    return JSONResponse(
        status_code = 500,
        content     = {"detail": "Error interno del servidor. Contacte al administrador."},
    )


# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(api_router)


# ── Health check público (sin autenticación) ──────────────────────────────────
@app.get("/health", tags=["sistema"], summary="Estado de la aplicación")
async def health_check():
    return {
        "status"  : "ok",
        "app"     : settings.APP_NAME,
        "version" : settings.APP_VERSION,
    }


# ── Arranque directo con uvicorn ──────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host    = "0.0.0.0",
        port    = 8000,
        reload  = settings.DEBUG,
    )
