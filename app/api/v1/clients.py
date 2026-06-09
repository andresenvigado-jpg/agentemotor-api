from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import db_session, get_current_user
from app.services.client_service import ClientService
from app.domain.schemas.client import ClientCreate, ClientUpdate, ClientOut, ClientSummary

router = APIRouter(prefix="/clients", tags=["clientes"])
Auth   = Depends(get_current_user)


@router.get(
    "/",
    response_model=list[ClientSummary],
    summary="Listar clientes activos",
)
async def list_clients(
    skip:  int = Query(0,   ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ClientService(db).get_all(skip, limit)


@router.get(
    "/search",
    response_model=list[ClientSummary],
    summary="Buscar clientes por nombre, cédula o ciudad",
)
async def search_clients(
    q:  str = Query(..., min_length=2, description="Término de búsqueda"),
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ClientService(db).search(q)


@router.post(
    "/",
    response_model=ClientOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear cliente",
)
async def create_client(
    data: ClientCreate,
    db:   AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ClientService(db).create(data)


@router.get(
    "/{client_id}",
    response_model=ClientOut,
    summary="Obtener cliente por ID",
)
async def get_client(
    client_id: int,
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ClientService(db).get_by_id(client_id)


@router.get(
    "/{client_id}/policies",
    summary="Obtener cliente con todas sus pólizas",
)
async def get_client_with_policies(
    client_id: int,
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ClientService(db).get_with_policies(client_id)


@router.put(
    "/{client_id}",
    response_model=ClientOut,
    summary="Actualizar datos del cliente",
)
async def update_client(
    client_id: int,
    data: ClientUpdate,
    db:   AsyncSession = Depends(db_session),
    _=Auth,
):
    return await ClientService(db).update(client_id, data)


@router.delete(
    "/{client_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Desactivar cliente (soft delete)",
)
async def deactivate_client(
    client_id: int,
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    await ClientService(db).deactivate(client_id)
