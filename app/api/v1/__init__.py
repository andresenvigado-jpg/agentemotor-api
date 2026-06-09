from fastapi import APIRouter
from app.api.v1 import auth, clients, policies, contacts, renewals, dashboard

router = APIRouter(prefix="/api/v1")
router.include_router(auth.router)
router.include_router(clients.router)
router.include_router(policies.router)
router.include_router(contacts.router)
router.include_router(renewals.router)
router.include_router(dashboard.router)
