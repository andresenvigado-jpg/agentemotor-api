import logging
from datetime import datetime
from app.db.session import AsyncSessionLocal
from app.services.policy_service import PolicyService

logger = logging.getLogger("agentemotor.scheduler")


async def job_recalculate_policy_statuses() -> None:
    """
    Job diario — corre cada mañana a las 7am.

    Recorre todas las pólizas no renovadas y actualiza su estado
    según la fecha actual. Esto garantiza que:

      - Una póliza que vence hoy pasa de EXPIRING_SOON → IN_RENEWAL_WINDOW
      - Una póliza vencida hace 31 días pasa de IN_RENEWAL_WINDOW → LOST
        (el asesor pierde la ventana regulatoria de Colombia)

    El resultado se loguea para auditoría.
    """
    start = datetime.utcnow()
    logger.info("Iniciando recálculo diario de estados de pólizas...")

    async with AsyncSessionLocal() as db:
        try:
            svc      = PolicyService(db)
            counters = await svc.bulk_recalculate_statuses()
            await db.commit()

            elapsed = (datetime.utcnow() - start).total_seconds()
            logger.info(
                "Recálculo completado en %.2fs — "
                "actualizadas: %d | sin cambio: %d | nuevas pérdidas: %d",
                elapsed,
                counters["updated"],
                counters["unchanged"],
                counters["newly_lost"],
            )

            if counters["newly_lost"] > 0:
                logger.warning(
                    "ALERTA: %d póliza(s) pasaron a LOST hoy — "
                    "el cliente puede irse con otro intermediario.",
                    counters["newly_lost"],
                )

        except Exception as exc:
            await db.rollback()
            logger.error("Error en recálculo de estados: %s", exc, exc_info=True)
            raise
