from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.renewal_repo import RenewalRepository
from app.repositories.policy_repo import PolicyRepository
from app.domain.models.renewal import Renewal
from app.domain.models.policy import PolicyStatus
from app.domain.schemas.renewal import RenewalCreate
from app.services.policy_service import PolicyService, compute_policy_status


class RenewalService:

    def __init__(self, db: AsyncSession) -> None:
        self.repo          = RenewalRepository(db)
        self.policy_repo   = PolicyRepository(db)
        self.policy_service = PolicyService(db)

    async def renew_policy(self, policy_id: int, data: RenewalCreate) -> tuple:
        """
        Registra la renovación de una póliza.
        Solo permite renovar si está en EXPIRING_SOON o IN_RENEWAL_WINDOW.
        """
        policy = await self.policy_repo.get_by_id(policy_id)
        if not policy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Póliza {policy_id} no encontrada",
            )

        if policy.status == PolicyStatus.LOST:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Esta póliza está fuera de la ventana de renovación (más de 30 días vencida). "
                    "La renovación se trata como nueva contratación."
                ),
            )

        if policy.status == PolicyStatus.RENEWED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Esta póliza ya fue renovada.",
            )

        return await self.policy_service.renew(policy, data)

    async def get_history(self, policy_id: int) -> list[Renewal]:
        return list(await self.repo.get_by_policy(policy_id))

    async def get_last(self, policy_id: int) -> Renewal | None:
        return await self.repo.get_last_renewal(policy_id)
