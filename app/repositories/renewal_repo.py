from typing import Sequence
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.base import BaseRepository
from app.domain.models.renewal import Renewal


class RenewalRepository(BaseRepository[Renewal]):

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Renewal, db)

    async def get_by_policy(self, policy_id: int) -> Sequence[Renewal]:
        """Historial completo de renovaciones de una póliza."""
        result = await self.db.execute(
            select(Renewal)
            .where(Renewal.policy_id == policy_id)
            .order_by(Renewal.renewed_at.desc())
        )
        return result.scalars().all()

    async def get_last_renewal(self, policy_id: int) -> Renewal | None:
        """Última renovación registrada para una póliza."""
        result = await self.db.execute(
            select(Renewal)
            .where(Renewal.policy_id == policy_id)
            .order_by(Renewal.renewed_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()
