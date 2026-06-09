import enum
from datetime import date, datetime
from sqlalchemy import ForeignKey, String, Date, DateTime, Float, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class PolicyType(str, enum.Enum):
    AUTO   = "auto"
    HOGAR  = "hogar"
    VIDA   = "vida"
    SALUD  = "salud"
    OTROS  = "otros"


class PolicyStatus(str, enum.Enum):
    ACTIVE               = "active"             # vence en más de 30 días
    EXPIRING_SOON        = "expiring_soon"       # vence en 0-30 días
    IN_RENEWAL_WINDOW    = "in_renewal_window"   # vencida hace 0-30 días (ventana crítica Colombia)
    RENEWED              = "renewed"             # renovada exitosamente
    LOST                 = "lost"               # vencida hace más de 30 días


class Policy(Base):
    __tablename__ = "policies"

    id:            Mapped[int]         = mapped_column(primary_key=True, autoincrement=True)
    client_id:     Mapped[int]         = mapped_column(ForeignKey("clients.id"), nullable=False)
    policy_type:   Mapped[PolicyType]  = mapped_column(SAEnum(PolicyType), nullable=False)
    policy_number: Mapped[str]         = mapped_column(String(60), unique=True, nullable=False)
    insurer:       Mapped[str]         = mapped_column(String(100), nullable=False)  # aseguradora
    expiry_date:   Mapped[date]        = mapped_column(Date, nullable=False)
    status:        Mapped[PolicyStatus] = mapped_column(
        SAEnum(PolicyStatus), default=PolicyStatus.ACTIVE, nullable=False
    )
    premium:       Mapped[float | None] = mapped_column(Float)   # valor de la prima en COP
    notes:         Mapped[str | None]   = mapped_column(String(500))
    created_at:    Mapped[datetime]     = mapped_column(DateTime, default=datetime.utcnow)
    updated_at:    Mapped[datetime]     = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    client:       Mapped["Client"]           = relationship(back_populates="policies")
    contact_logs: Mapped[list["ContactLog"]] = relationship(
        back_populates="policy", cascade="all, delete-orphan"
    )
    renewals:     Mapped[list["Renewal"]]    = relationship(
        back_populates="policy", cascade="all, delete-orphan"
    )

    @property
    def days_to_expiry(self) -> int:
        """Días para vencer. Negativo = ya venció."""
        return (self.expiry_date - date.today()).days

    def __repr__(self) -> str:
        return f"<Policy id={self.id} number={self.policy_number!r} status={self.status}>"
