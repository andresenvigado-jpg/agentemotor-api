from datetime import date, datetime
from sqlalchemy import ForeignKey, Date, DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Renewal(Base):
    __tablename__ = "renewals"

    id:              Mapped[int]        = mapped_column(primary_key=True, autoincrement=True)
    policy_id:       Mapped[int]        = mapped_column(ForeignKey("policies.id"), nullable=False)
    previous_expiry: Mapped[date]       = mapped_column(Date, nullable=False)
    new_expiry:      Mapped[date]       = mapped_column(Date, nullable=False)
    new_premium:     Mapped[float | None] = mapped_column(Float)
    insurer:         Mapped[str | None]  = mapped_column(String(100))  # puede cambiar de aseguradora
    notes:           Mapped[str | None]  = mapped_column(String(500))
    renewed_at:      Mapped[datetime]   = mapped_column(DateTime, default=datetime.utcnow)

    policy: Mapped["Policy"] = relationship(back_populates="renewals")

    def __repr__(self) -> str:
        return (
            f"<Renewal id={self.id} policy_id={self.policy_id} "
            f"new_expiry={self.new_expiry}>"
        )
