from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # App
    APP_NAME: str = "Agentemotor_API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Base de datos
    DATABASE_URL: str = "sqlite+aiosqlite:///./agentemotor.db"

    # Seguridad JWT
    SECRET_KEY: str = "cambia-esta-clave-en-produccion-por-una-segura"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 480  # 8 horas

    # Regla de negocio Colombia
    RENEWAL_WINDOW_DAYS: int = 30   # días después del vencimiento en que aún es renovación
    EXPIRING_ALERT_DAYS: int = 30   # días antes del vencimiento para alertar

    # Scheduler
    DAILY_JOB_HOUR: int = 7         # hora en que recalcula estados (7am)
    DAILY_JOB_MINUTE: int = 0


settings = Settings()
