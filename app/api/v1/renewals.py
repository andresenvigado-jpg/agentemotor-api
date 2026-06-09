from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import db_session, get_current_user
from app.services.renewal_service import RenewalService
from app.domain.schemas.renewal import RenewalCreate, RenewalOut
from app.domain.schemas.policy import PolicyOut

router = APIRouter(prefix="/renewals", tags=["renovaciones"])
Auth   = Depends(get_current_user)


@router.post(
    "/policy/{policy_id}",
    summary="Renovar una póliza",
    status_code=status.HTTP_201_CREATED,
    description=(
        "Registra la renovación. Solo permitido si la póliza está en "
        "EXPIRING_SOON o IN_RENEWAL_WINDOW (ventana Colombia 30 días). "
        "Retorna la póliza actualizada y el registro de renovación."
    ),
)
async def renew_policy(
    policy_id: int,
    data:      RenewalCreate,
    db:        AsyncSession = Depends(db_session),
    _=Auth,
):
    svc             = RenewalService(db)
    policy, renewal = await svc.renew_policy(policy_id, data)
    return {
        "policy":  PolicyOut.model_validate(policy),
        "renewal": RenewalOut.model_validate(renewal),
    }


@router.get(
    "/policy/{policy_id}",
    response_model=list[RenewalOut],
    summary="Historial de renovaciones de una póliza",
)
async def get_renewal_history(
    policy_id: int,
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await RenewalService(db).get_history(policy_id)


@router.get(
    "/policy/{policy_id}/last",
    response_model=RenewalOut | None,
    summary="Última renovación de una póliza",
)
async def get_last_renewal(
    policy_id: int,
    db: AsyncSession = Depends(db_session),
    _=Auth,
):
    return await RenewalService(db).get_last(policy_id)
