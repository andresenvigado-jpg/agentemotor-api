from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.contact_repo import ContactRepository
from app.repositories.policy_repo import PolicyRepository
from app.domain.models.contact_log import ContactLog, ContactResult
from app.domain.schemas.contact_log import ContactLogCreate, ContactLogUpdate


class ContactService:

    def __init__(self, db: AsyncSession) -> None:
        self.repo        = ContactRepository(db)
        self.policy_repo = PolicyRepository(db)

    async def register(self, data: ContactLogCreate) -> ContactLog:
        """
        Registra una gestión (llamada, WhatsApp, etc.) sobre una póliza.
        Reemplaza la marca 'X' en la columna gestionado del Excel de María.
        """
        policy = await self.policy_repo.get_by_id(data.policy_id)
        if not policy:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Póliza {data.policy_id} no encontrada",
            )

        log = ContactLog(
            policy_id = data.policy_id,
            channel   = data.channel,
            result    = data.result,
            notes     = data.notes,
        )
        return await self.repo.create(log)

    async def get_history(
        self, policy_id: int, skip: int = 0, limit: int = 50
    ) -> list[ContactLog]:
        """Historial completo de gestiones de una póliza."""
        return list(await self.repo.get_by_policy(policy_id, skip, limit))

    async def get_last_contact(self, policy_id: int) -> ContactLog | None:
        return await self.repo.get_last_contact(policy_id)

    async def update_result(
        self, log_id: int, data: ContactLogUpdate
    ) -> ContactLog:
        """Actualiza el resultado de una gestión ya registrada."""
        log = await self.repo.get_by_id(log_id)
        if not log:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Gestión {log_id} no encontrada",
            )
        return await self.repo.update(log, data.model_dump(exclude_none=True))

    async def get_pending(self) -> list[ContactLog]:
        """Gestiones marcadas como pendientes — requieren seguimiento."""
        return list(await self.repo.get_by_result(ContactResult.PENDIENTE))
