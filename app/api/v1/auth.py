from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from jose import jwt
from passlib.context import CryptContext
from app.config import settings
from app.domain.schemas.auth import Token

router = APIRouter(prefix="/auth", tags=["autenticación"])

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ── Usuario hardcodeado para arranque rápido ─────────────────────────────────
# En producción reemplazar por tabla users en SQLite
FAKE_USER = {
    "username": "agentemotor",
    "hashed_password": pwd_context.hash("agentemotor2024"),
}


def create_access_token(subject: str) -> str:
    expire  = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


@router.post(
    "/login",
    response_model=Token,
    summary="Iniciar sesión",
    description="Retorna un token JWT válido por 8 horas.",
)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user_ok = form_data.username == FAKE_USER["username"]
    pass_ok = pwd_context.verify(form_data.password, FAKE_USER["hashed_password"])

    if not user_ok or not pass_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(form_data.username)
    return Token(access_token=token)
