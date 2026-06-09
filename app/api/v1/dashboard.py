from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import db_session, get_current_user
from app.services.alert_service import AlertService
from app.domain.schemas.dashboard import WeeklySummary, DashboardStats, PolicyWithClient

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
Auth   = Depends(get_current_user)


@router.get(
    "/stats",
    response_model=DashboardStats,
    summary="Métricas globales del portafolio",
    description="Total de clientes, pólizas por estado y tasa de conversión del mes.",
)
async def get_stats(
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await AlertService(db).get_dashboard_stats()


@router.get(
    "/weekly-summary",
    response_model=WeeklySummary,
    summary="Resumen semanal — lista del lunes",
    description=(
        "Devuelve las pólizas agrupadas por urgencia: "
        "críticas (ventana 30 días activa), urgentes (vencen esta semana) "
        "y próximas (vencen este mes). Reemplaza el filtro manual del Excel."
    ),
)
async def get_weekly_summary(
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await AlertService(db).get_weekly_summary()


@router.get(
    "/critical",
    response_model=list[PolicyWithClient],
    summary="Pólizas en ventana de renovación — prioridad máxima",
    description=(
        "Pólizas vencidas hace 0-30 días. "
        "El asesor aún puede renovar sin que el cliente pierda historial. "
        "Ordenadas por las más vencidas primero."
    ),
)
async def get_critical(
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await AlertService(db).get_critical_policies()
