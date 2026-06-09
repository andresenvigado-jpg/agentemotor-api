from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import db_session, get_current_user
from app.services.contact_service import ContactService
from app.domain.schemas.contact_log import ContactLogCreate, ContactLogUpdate, ContactLogOut

router = APIRouter(prefix="/contacts", tags=["gestiones"])
Auth   = Depends(get_current_user)


@router.post(
    "/",
    response_model=ContactLogOut,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar gestión sobre una póliza",
    description=(
        "Reemplaza la marca 'X' en el Excel. "
        "Guarda canal (llamada, WhatsApp, email), resultado y notas."
    ),
)
async def register_contact(
    data: ContactLogCreate,
    db:   AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ContactService(db).register(data)


@router.get(
    "/policy/{policy_id}",
    response_model=list[ContactLogOut],
    summary="Historial de gestiones de una póliza",
)
async def get_contact_history(
    policy_id: int,
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ContactService(db).get_history(policy_id)


@router.get(
    "/policy/{policy_id}/last",
    response_model=ContactLogOut | None,
    summary="Última gestión registrada para una póliza",
)
async def get_last_contact(
    policy_id: int,
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ContactService(db).get_last_contact(policy_id)


@router.put(
    "/{log_id}",
    response_model=ContactLogOut,
    summary="Actualizar resultado de una gestión",
)
async def update_contact(
    log_id: int,
    data:   ContactLogUpdate,
    db:     AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ContactService(db).update_result(log_id, data)


@router.get(
    "/pending",
    response_model=list[ContactLogOut],
    summary="Gestiones pendientes de seguimiento",
)
async def get_pending_contacts(
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ContactService(db).get_pending()
