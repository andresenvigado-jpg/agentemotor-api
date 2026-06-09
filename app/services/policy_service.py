from datetime import date
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.policy_repo import PolicyRepository
from app.repositories.renewal_repo import RenewalRepository
from app.domain.models.policy import Policy, PolicyStatus
from app.domain.schemas.policy import PolicyCreate, PolicyUpdate
from app.domain.schemas.renewal import RenewalCreate
from app.domain.models.renewal import Renewal
from app.config import settings


def compute_policy_status(expiry_date: date, today: date | None = None) -> PolicyStatus:
    """
    Función pura — implementa la ventana regulatoria colombiana.

    Regla:
      - Más de 30 días para vencer       → ACTIVE
      - 0 a 30 días para vencer          → EXPIRING_SOON
      - Vencida hace 0 a 30 días         → IN_RENEWAL_WINDOW  ← crítica
      - Vencida hace más de 30 días      → LOST

    Una póliza LOST significa que el cliente puede irse con otro intermediario
    y la operación ya se trata como nueva contratación.
    """
    today = today or date.today()
    days  = (expiry_date - today).days

    if days > settings.EXPIRING_ALERT_DAYS:
        return PolicyStatus.ACTIVE
    elif days >= 0:
        return PolicyStatus.EXPIRING_SOON
    elif days >= -settings.RENEWAL_WINDOW_DAYS:
        return PolicyStatus.IN_RENEWAL_WINDOW
    else:
        return PolicyStatus.LOST


class PolicyService:

    def __init__(self, db: AsyncSession) -> None:
        self.repo         = PolicyRepository(db)
        self.renewal_repo = RenewalRepository(db)

    async def create(self, data: PolicyCreate) -> Policy:
        policy = Policy(
            client_id     = data.client_id,
            policy_type   = data.policy_type,
            policy_number = data.policy_number,
            insurer       = data.insurer,
            expiry_date   = data.expiry_date,
            premium       = data.premium,
            notes         = data.notes,
            status        = compute_policy_status(data.expiry_date),
        )
        return await self.repo.create(policy)

    async def get_by_id(self, policy_id: int) -> Policy | None:
        return await self.repo.get_by_id(policy_id)

    async def get_by_client(self, client_id: int) -> list[Policy]:
        return list(await self.repo.get_by_client(client_id))

    async def update(self, policy: Policy, data: PolicyUpdate) -> Policy:
        update_dict = data.model_dump(exclude_none=True)

        # Si cambia la fecha de vencimiento, recalcula el estado
        if "expiry_date" in update_dict and policy.status != PolicyStatus.RENEWED:
            update_dict["status"] = compute_policy_status(update_dict["expiry_date"])

        return await self.repo.update(policy, update_dict)

    async def renew(self, policy: Policy, data: RenewalCreate) -> tuple[Policy, Renewal]:
        """
        Registra una renovación:
        1. Guarda el registro histórico en la tabla renewals
        2. Actualiza la póliza con la nueva fecha y estado RENEWED → ACTIVE
        """
        renewal = Renewal(
            policy_id       = policy.id,
            previous_expiry = policy.expiry_date,
            new_expiry      = data.new_expiry,
            new_premium     = data.new_premium,
            insurer         = data.insurer or policy.insurer,
            notes           = data.notes,
        )
        await self.renewal_repo.create(renewal)

        # La póliza vuelve al ciclo activo con la nueva fecha
        new_status = compute_policy_status(data.new_expiry)
        updated = await self.repo.update(policy, {
            "expiry_date": data.new_expiry,
            "premium"    : data.new_premium or policy.premium,
            "insurer"    : data.insurer or policy.insurer,
            "status"     : new_status,
        })
        return updated, renewal

    async def bulk_recalculate_statuses(self) -> dict[str, int]:
        """
        Recalcula el estado de TODAS las pólizas no renovadas.
        Llamado por el scheduler cada mañana a las 7am.
        Retorna conteo de cambios por tipo para logging.
        """
        policies = await self.repo.get_all_active_for_recalculation()
        counters: dict[str, int] = {"unchanged": 0, "updated": 0, "newly_lost": 0}

        for policy in policies:
            new_status = compute_policy_status(policy.expiry_date)
            if new_status != policy.status:
                if new_status == PolicyStatus.LOST:
                    counters["newly_lost"] += 1
                await self.repo.bulk_update_status(policy.id, new_status)
                counters["updated"] += 1
            else:
                counters["unchanged"] += 1

        return counters

    async def get_all_by_status(
        self, status: PolicyStatus, skip: int = 0, limit: int = 100
    ) -> list[Policy]:
        return list(await self.repo.get_by_status(status, skip, limit))
