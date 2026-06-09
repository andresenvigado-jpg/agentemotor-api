from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from app.config import settings

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    connect_args={"check_same_thread": False},
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
    autocommit=False,
)


async def get_db() -> AsyncSession:
    """Dependencia FastAPI: entrega una sesión y la cierra al terminar."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def create_all_tables() -> None:
    """Crea todas las tablas en SQLite al arrancar (útil en desarrollo)."""
    from app.db.base import Base
    import app.domain.models  # noqa: F401 — importa todos los modelos para que Base los conozca

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
