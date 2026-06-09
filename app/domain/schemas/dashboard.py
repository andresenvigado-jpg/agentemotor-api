from pydantic import BaseModel
from app.domain.schemas.policy import PolicySummary
from app.domain.schemas.client import ClientSummary


class PolicyWithClient(BaseModel):
    """Póliza enriquecida con datos del cliente — usada en dashboard y alertas."""
    policy:  PolicySummary
    client:  ClientSummary

    model_config = {"from_attributes": True}


class WeeklySummary(BaseModel):
    """Resumen semanal que reemplaza el Excel del lunes de María."""
    critical:  list[PolicyWithClient]  # IN_RENEWAL_WINDOW — actuar YA
    urgent:    list[PolicyWithClient]  # EXPIRING_SOON esta semana (≤7 días)
    upcoming:  list[PolicyWithClient]  # EXPIRING_SOON este mes (8-30 días)
    total_critical: int
    total_urgent:   int
    total_upcoming: int
    days_remaining_in_window: dict[int, int]  # policy_id → días restantes en ventana


class DashboardStats(BaseModel):
    """Métricas generales del portafolio."""
    total_clients:          int
    total_policies:         int
    active:                 int
    expiring_soon:          int
    in_renewal_window:      int
    lost:                   int
    renewed_this_month:     int
    conversion_rate:        float   # renovadas / (renovadas + perdidas) * 100
