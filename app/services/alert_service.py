from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.policy_repo import PolicyRepository
from app.repositories.client_repo import ClientRepository
from app.domain.schemas.dashboard import WeeklySummary, DashboardStats, PolicyWithClient
from app.domain.schemas.policy import PolicySummary
from app.domain.schemas.client import ClientSummary
from app.domain.models.policy import PolicyStatus
from app.config import settings


class AlertService:

    def __init__(self, db: AsyncSession) -> None:
        self.policy_repo = PolicyRepository(db)
        self.client_repo = ClientRepository(db)

    async def get_weekly_summary(self) -> WeeklySummary:
        """
        Genera el resumen semanal que reemplaza el filtro del Excel del lunes.

        Prioridad:
          1. critical  — IN_RENEWAL_WINDOW: vencidas, ventana aún abierta
          2. urgent    — EXPIRING_SOON: vencen en los próximos 7 días
          3. upcoming  — EXPIRING_SOON: vencen entre 8 y 30 días
        """
        today = date.today()

        # Pólizas en ventana crítica (vencidas hace 0-30 días)
        critical_policies = await self.policy_repo.get_in_renewal_window()

        # Pólizas que vencen esta semana (0-7 días)
        expiring_7  = await self.policy_repo.get_expiring_in_days(7)

        # Pólizas que vencen este mes (0-30 días) — quitamos las de esta semana
        expiring_30 = await self.policy_repo.get_expiring_in_days(30)
        upcoming_policies = [
            p for p in expiring_30
            if (p.expiry_date - today).days > 7
        ]

        # Construir respuesta enriquecida con datos del cliente
        critical = await self._enrich(critical_policies)
        urgent   = await self._enrich(expiring_7)
        upcoming = await self._enrich(upcoming_policies)

        # Días restantes en ventana para cada póliza crítica
        days_remaining = {
            p.policy.id: settings.RENEWAL_WINDOW_DAYS + (p.policy.days_to_expiry)
            for p in critical
        }

        return WeeklySummary(
            critical               = critical,
            urgent                 = urgent,
            upcoming               = upcoming,
            total_critical         = len(critical),
            total_urgent           = len(urgent),
            total_upcoming         = len(upcoming),
            days_remaining_in_window = days_remaining,
        )

    async def get_critical_policies(self) -> list[PolicyWithClient]:
        """
        Pólizas en ventana de renovación ordenadas por urgencia.
        Las más vencidas primero — quedan menos días para actuar.
        """
        policies = await self.policy_repo.get_in_renewal_window()
        return await self._enrich(policies)

    async def get_dashboard_stats(self) -> DashboardStats:
        """Métricas globales del portafolio para la pantalla principal."""
        counts          = await self.policy_repo.count_by_status()
        total_clients   = await self.client_repo.count()
        total_policies  = sum(counts.values())
        renewed_month   = await self.policy_repo.count_renewed_this_month()

        lost    = counts.get(PolicyStatus.LOST.value, 0)
        renewed = counts.get(PolicyStatus.RENEWED.value, 0)
        total_closed = renewed + lost
        conversion = round((renewed / total_closed * 100), 1) if total_closed > 0 else 0.0

        return DashboardStats(
            total_clients         = total_clients,
            total_policies        = total_policies,
            active                = counts.get(PolicyStatus.ACTIVE.value, 0),
            expiring_soon         = counts.get(PolicyStatus.EXPIRING_SOON.value, 0),
            in_renewal_window     = counts.get(PolicyStatus.IN_RENEWAL_WINDOW.value, 0),
            lost                  = lost,
            renewed_this_month    = renewed_month,
            conversion_rate       = conversion,
        )

    # ── Helpers privados ─────────────────────────────────────────────────────

    async def _enrich(self, policies) -> list[PolicyWithClient]:
        """
        Combina cada póliza con los datos de su cliente.
        Evita N+1 queries cargando clientes únicos en un solo batch.
        """
        if not policies:
            return []

        # IDs únicos de clientes
        client_ids = list({p.client_id for p in policies})
        clients    = {
            c.id: c
            for c in await self._load_clients(client_ids)
        }

        result = []
        for policy in policies:
            client = clients.get(policy.client_id)
            if not client:
                continue

            days = (policy.expiry_date - date.today()).days

            if days > 30:
                window_status = f"Vigente — vence en {days} días"
            elif days >= 0:
                window_status = f"Por vencer — quedan {days} días"
            elif days >= -30:
                window_status = f"Vencida hace {abs(days)} días — VENTANA ACTIVA ({30 + days} días restantes)"
            else:
                window_status = f"Vencida hace {abs(days)} días — fuera de ventana"

            result.append(PolicyWithClient(
                policy=PolicySummary(
                    id             = policy.id,
                    client_id      = policy.client_id,
                    policy_type    = policy.policy_type,
                    policy_number  = policy.policy_number,
                    insurer        = policy.insurer,
                    expiry_date    = policy.expiry_date,
                    status         = policy.status,
                    days_to_expiry = days,
                    window_status  = window_status,
                ),
                client=ClientSummary(
                    id        = client.id,
                    full_name = client.full_name,
                    id_number = client.id_number,
                    phone     = client.phone,
                    city      = client.city,
                    is_active = client.is_active,
                ),
            ))

        return result

    async def _load_clients(self, client_ids: list[int]):
        from sqlalchemy import select
        from app.domain.models.client import Client
        from sqlalchemy.ext.asyncio import AsyncSession

        result = await self.client_repo.db.execute(
            select(Client).where(Client.id.in_(client_ids))
        )
        return result.scalars().all()
