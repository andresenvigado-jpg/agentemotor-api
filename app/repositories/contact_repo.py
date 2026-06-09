from typing import Sequence
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.base import BaseRepository
from app.domain.models.contact_log import ContactLog, ContactResult


class ContactRepository(BaseRepository[ContactLog]):

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(ContactLog, db)

    async def get_by_policy(
        self, policy_id: int, skip: int = 0, limit: int = 50
    ) -> Sequence[ContactLog]:
        """Historial completo de gestiones de una póliza, más reciente primero."""
        result = await self.db.execute(
            select(ContactLog)
            .where(ContactLog.policy_id == policy_id)
            .order_by(ContactLog.contacted_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_last_contact(self, policy_id: int) -> ContactLog | None:
        """Última gestión registrada para una póliza."""
        result = await self.db.execute(
            select(ContactLog)
            .where(ContactLog.policy_id == policy_id)
            .order_by(ContactLog.contacted_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_by_result(
        self, result_filter: ContactResult, skip: int = 0, limit: int = 100
    ) -> Sequence[ContactLog]:
        """Filtra gestiones por resultado (interesado, no_contesta, etc.)."""
        result = await self.db.execute(
            select(ContactLog)
            .where(ContactLog.result == result_filter)
            .order_by(ContactLog.contacted_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
