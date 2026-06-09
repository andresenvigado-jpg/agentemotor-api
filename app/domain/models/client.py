from datetime import datetime
from sqlalchemy import String, DateTime, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class Client(Base):
    __tablename__ = "clients"

    id:         Mapped[int]  = mapped_column(primary_key=True, autoincrement=True)
    full_name:  Mapped[str]  = mapped_column(String(120), nullable=False)
    id_number:  Mapped[str]  = mapped_column(String(20), unique=True, nullable=False)  # cédula / NIT
    phone:      Mapped[str | None] = mapped_column(String(20))
    email:      Mapped[str | None] = mapped_column(String(120))
    city:       Mapped[str | None] = mapped_column(String(80))
    notes:      Mapped[str | None] = mapped_column(String(500))
    is_active:  Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    policies: Mapped[list["Policy"]] = relationship(
        back_populates="client", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Client id={self.id} name={self.full_name!r}>"
