from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.client_repo import ClientRepository
from app.domain.models.client import Client
from app.domain.schemas.client import ClientCreate, ClientUpdate


class ClientService:

    def __init__(self, db: AsyncSession) -> None:
        self.repo = ClientRepository(db)

    async def create(self, data: ClientCreate) -> Client:
        existing = await self.repo.get_by_id_number(data.id_number)
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Ya existe un cliente con la cédula/NIT {data.id_number}",
            )
        client = Client(**data.model_dump())
        return await self.repo.create(client)

    async def get_by_id(self, client_id: int) -> Client:
        client = await self.repo.get_by_id(client_id)
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cliente {client_id} no encontrado",
            )
        return client

    async def get_with_policies(self, client_id: int) -> Client:
        client = await self.repo.get_with_policies(client_id)
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Cliente {client_id} no encontrado",
            )
        return client

    async def get_all(self, skip: int = 0, limit: int = 100) -> list[Client]:
        return list(await self.repo.get_active(skip, limit))

    async def search(self, query: str) -> list[Client]:
        if len(query) < 2:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El término de búsqueda debe tener al menos 2 caracteres",
            )
        return list(await self.repo.search(query))

    async def update(self, client_id: int, data: ClientUpdate) -> Client:
        client = await self.get_by_id(client_id)
        return await self.repo.update(client, data.model_dump(exclude_none=True))

    async def deactivate(self, client_id: int) -> Client:
        client = await self.get_by_id(client_id)
        return await self.repo.update(client, {"is_active": False})

    async def count(self) -> int:
        return await self.repo.count()
