import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.main import app
from app.db.base import Base
from app.db.session import get_db
import app.domain.models  # noqa: F401 — registra todos los modelos en Base

# ── Motor SQLite en memoria — aislado por sesión de test ─────────────────────
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine_test = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    bind=engine_test,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


# ── Override de la dependencia get_db ────────────────────────────────────────
async def override_get_db():
    async with TestSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

app.dependency_overrides[get_db] = override_get_db


# ── Fixtures ──────────────────────────────────────────────────────────────────
@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_database():
    """Crea todas las tablas antes de cada test y las elimina al terminar."""
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine_test.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def db() -> AsyncSession:
    """Sesión de base de datos para tests unitarios de servicios."""
    async with TestSessionLocal() as session:
        yield session


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    """Cliente HTTP para tests de integración de los endpoints."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


@pytest_asyncio.fixture
async def auth_token(client: AsyncClient) -> str:
    """Obtiene un token JWT válido para usar en endpoints protegidos."""
    response = await client.post(
        "/api/v1/auth/login",
        data={"username": "agentemotor", "password": "agentemotor2024"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


@pytest_asyncio.fixture
async def auth_headers(auth_token: str) -> dict:
    return {"Authorization": f"Bearer {auth_token}"}


# ── Helpers de datos de prueba ────────────────────────────────────────────────
async def create_test_client(db: AsyncSession, id_number: str = "1020304050") -> dict:
    from app.domain.models.client import Client
    client = Client(
        full_name = "María García",
        id_number = id_number,
        phone     = "3001234567",
        email     = "maria@test.com",
        city      = "Medellín",
    )
    db.add(client)
    await db.flush()
    await db.refresh(client)
    return client


async def create_test_policy(
    db: AsyncSession,
    client_id: int,
    expiry_date,
    policy_number: str = "POL-001",
):
    from app.domain.models.policy import Policy, PolicyType
    from app.services.policy_service import compute_policy_status
    policy = Policy(
        client_id     = client_id,
        policy_type   = PolicyType.AUTO,
        policy_number = policy_number,
        insurer       = "Sura",
        expiry_date   = expiry_date,
        premium       = 1_200_000,
        status        = compute_policy_status(expiry_date),
    )
    db.add(policy)
    await db.flush()
    await db.refresh(policy)
    return policy
