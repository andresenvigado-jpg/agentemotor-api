from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import db_session, get_current_user
from app.services.policy_service import PolicyService
from app.domain.models.policy import PolicyStatus
from app.domain.schemas.policy import PolicyCreate, PolicyUpdate, PolicyOut, PolicySummary

router = APIRouter(prefix="/policies", tags=["pólizas"])
Auth   = Depends(get_current_user)


@router.get(
    "/",
    response_model=list[PolicySummary],
    summary="Listar pólizas, opcionalmente filtradas por estado",
)
async def list_policies(
    status_filter: PolicyStatus | None = Query(
        None,
        alias="status",
        description="Filtrar por estado: active | expiring_soon | in_renewal_window | renewed | lost",
    ),
    skip:  int = Query(0,   ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    svc = PolicyService(db)
    if status_filter:
        policies = await svc.get_all_by_status(status_filter, skip, limit)
    else:
        policies = await svc.repo.get_all(skip, limit)
    return policies


@router.post(
    "/",
    response_model=PolicyOut,
    status_code=status.HTTP_201_CREATED,
    summary="Crear póliza",
)
async def create_policy(
    data: PolicyCreate,
    db:   AsyncSession = Depends(db_session),
    _=Auth,
):
    return await PolicyService(db).create(data)


@router.get(
    "/{policy_id}",
    response_model=PolicyOut,
    summary="Obtener póliza por ID",
)
async def get_policy(
    policy_id: int,
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    svc    = PolicyService(db)
    policy = await svc.get_by_id(policy_id)
    if not policy:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Póliza no encontrada")
    return policy


@router.put(
    "/{policy_id}",
    response_model=PolicyOut,
    summary="Actualizar póliza",
)
async def update_policy(
    policy_id: int,
    data: PolicyUpdate,
    db:   AsyncSession = Depends(db_session),
    _=Auth,
):
    svc    = PolicyService(db)
    policy = await svc.get_by_id(policy_id)
    if not policy:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Póliza no encontrada")
    return await svc.update(policy, data)


@router.get(
    "/client/{client_id}",
    response_model=list[PolicySummary],
    summary="Listar pólizas de un cliente",
)
async def get_policies_by_client(
    client_id: int,
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await PolicyService(db).get_by_client(client_id)
