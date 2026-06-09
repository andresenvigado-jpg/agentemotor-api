from datetime import date, timedelta
from typing import Sequence
from sqlalchemy import select, and_, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.repositories.base import BaseRepository
from app.domain.models.policy import Policy, PolicyStatus


class PolicyRepository(BaseRepository[Policy]):

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Policy, db)

    async def get_by_policy_number(self, policy_number: str) -> Policy | None:
        result = await self.db.execute(
            select(Policy).where(Policy.policy_number == policy_number)
        )
        return result.scalar_one_or_none()

    async def get_by_client(self, client_id: int) -> Sequence[Policy]:
        """Todas las pólizas de un cliente, ordenadas por fecha de vencimiento."""
        result = await self.db.execute(
            select(Policy)
            .where(Policy.client_id == client_id)
            .order_by(Policy.expiry_date)
        )
        return result.scalars().all()

    async def get_by_status(
        self, status: PolicyStatus, skip: int = 0, limit: int = 100
    ) -> Sequence[Policy]:
        result = await self.db.execute(
            select(Policy)
            .where(Policy.status == status)
            .order_by(Policy.expiry_date)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_with_client(self, policy_id: int) -> Policy | None:
        """Carga la póliza junto con su cliente (eager load)."""
        result = await self.db.execute(
            select(Policy)
            .options(selectinload(Policy.client))
            .where(Policy.id == policy_id)
        )
        return result.scalar_one_or_none()

    async def get_expiring_in_days(self, days: int) -> Sequence[Policy]:
        """Pólizas que vencen en los próximos N días."""
        today = date.today()
        limit = today + timedelta(days=days)
        result = await self.db.execute(
            select(Policy)
            .options(selectinload(Policy.client))
            .where(
                and_(
                    Policy.expiry_date >= today,
                    Policy.expiry_date <= limit,
                    Policy.status != PolicyStatus.RENEWED,
                )
            )
            .order_by(Policy.expiry_date)
        )
        return result.scalars().all()

    async def get_in_renewal_window(self) -> Sequence[Policy]:
        """
        Pólizas vencidas hace 0-30 días — ventana regulatoria Colombia.
        Son las más críticas: el asesor aún puede renovar sin perder historial.
        """
        today      = date.today()
        window_end = today - timedelta(days=1)          # vencidas (al menos ayer)
        window_start = today - timedelta(days=30)       # máximo 30 días atrás
        result = await self.db.execute(
            select(Policy)
            .options(selectinload(Policy.client))
            .where(
                and_(
                    Policy.expiry_date >= window_start,
                    Policy.expiry_date <= window_end,
                    Policy.status == PolicyStatus.IN_RENEWAL_WINDOW,
                )
            )
            .order_by(Policy.expiry_date)               # las más vencidas primero
        )
        return result.scalars().all()

    async def get_lost(self, skip: int = 0, limit: int = 100) -> Sequence[Policy]:
        """Pólizas perdidas (vencidas hace más de 30 días)."""
        result = await self.db.execute(
            select(Policy)
            .options(selectinload(Policy.client))
            .where(Policy.status == PolicyStatus.LOST)
            .order_by(Policy.expiry_date.desc())
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_all_active_for_recalculation(self) -> Sequence[Policy]:
        """
        Devuelve todas las pólizas no renovadas para recalcular su estado.
        Usado por el scheduler diario.
        """
        result = await self.db.execute(
            select(Policy).where(Policy.status != PolicyStatus.RENEWED)
        )
        return result.scalars().all()

    async def bulk_update_status(self, policy_id: int, new_status: PolicyStatus) -> None:
        """Actualiza el estado de una póliza sin cargarla en memoria."""
        await self.db.execute(
            update(Policy)
            .where(Policy.id == policy_id)
            .values(status=new_status)
        )

    async def count_by_status(self) -> dict[str, int]:
        """Conteo por cada estado — usado en el dashboard de estadísticas."""
        from sqlalchemy import func
        result = await self.db.execute(
            select(Policy.status, func.count(Policy.id))
            .group_by(Policy.status)
        )
        return {row[0].value: row[1] for row in result.all()}

    async def count_renewed_this_month(self) -> int:
        from sqlalchemy import func, extract
        today = date.today()
        result = await self.db.execute(
            select(func.count(Policy.id))
            .where(
                and_(
                    Policy.status == PolicyStatus.RENEWED,
                    extract("month", Policy.updated_at) == today.month,
                    extract("year",  Policy.updated_at) == today.year,
                )
            )
        )
        return result.scalar_one()
