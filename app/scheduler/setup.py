import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from app.config import settings
from app.scheduler.jobs import job_recalculate_policy_statuses

logger = logging.getLogger("agentemotor.scheduler")


def create_scheduler() -> AsyncIOScheduler:
    """
    Crea y configura el scheduler con todos los jobs registrados.
    El scheduler se inicia en el lifespan de FastAPI y se detiene
    limpiamente al apagar la aplicación.
    """
    scheduler = AsyncIOScheduler(timezone="America/Bogota")

    # ── Job diario: recálculo de estados ────────────────────────────────────
    scheduler.add_job(
        func        = job_recalculate_policy_statuses,
        trigger     = CronTrigger(
            hour   = settings.DAILY_JOB_HOUR,
            minute = settings.DAILY_JOB_MINUTE,
        ),
        id          = "recalculate_policy_statuses",
        name        = "Recálculo diario de estados de pólizas",
        replace_existing = True,
        misfire_grace_time = 3600,   # tolera hasta 1h de retraso (ej. servidor apagado)
    )

    logger.info(
        "Scheduler configurado — job diario a las %02d:%02d (hora Bogotá)",
        settings.DAILY_JOB_HOUR,
        settings.DAILY_JOB_MINUTE,
    )

    return scheduler
