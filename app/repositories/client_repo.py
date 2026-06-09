from typing import Sequence
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.repositories.base import BaseRepository
from app.domain.models.client import Client


class ClientRepository(BaseRepository[Client]):

    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Client, db)

    async def get_by_id_number(self, id_number: str) -> Client | None:
        """Busca por cédula o NIT — único identificador del cliente."""
        result = await self.db.execute(
            select(Client).where(Client.id_number == id_number)
        )
        return result.scalar_one_or_none()

    async def get_with_policies(self, client_id: int) -> Client | None:
        """Carga el cliente junto con todas sus pólizas (eager load)."""
        result = await self.db.execute(
            select(Client)
            .options(selectinload(Client.policies))
            .where(Client.id == client_id)
        )
        return result.scalar_one_or_none()

    async def search(self, query: str, skip: int = 0, limit: int = 50) -> Sequence[Client]:
        """Búsqueda por nombre, cédula o ciudad."""
        like = f"%{query}%"
        result = await self.db.execute(
            select(Client)
            .where(
                or_(
                    Client.full_name.ilike(like),
                    Client.id_number.ilike(like),
                    Client.city.ilike(like),
                )
            )
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()

    async def get_active(self, skip: int = 0, limit: int = 100) -> Sequence[Client]:
        result = await self.db.execute(
            select(Client)
            .where(Client.is_active == True)  # noqa: E712
            .order_by(Client.full_name)
            .offset(skip)
            .limit(limit)
        )
        return result.scalars().all()
