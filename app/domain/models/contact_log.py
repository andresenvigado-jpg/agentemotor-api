import enum
from datetime import datetime
from sqlalchemy import ForeignKey, String, DateTime, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base


class ContactChannel(str, enum.Enum):
    LLAMADA  = "llamada"
    WHATSAPP = "whatsapp"
    EMAIL    = "email"
    VISITA   = "visita"


class ContactResult(str, enum.Enum):
    INTERESADO    = "interesado"
    NO_CONTESTA   = "no_contesta"
    PENDIENTE     = "pendiente"
    RENOVO        = "renovo"
    DECLINO       = "declino"


class ContactLog(Base):
    __tablename__ = "contact_logs"

    id:         Mapped[int]           = mapped_column(primary_key=True, autoincrement=True)
    policy_id:  Mapped[int]           = mapped_column(ForeignKey("policies.id"), nullable=False)
    channel:    Mapped[ContactChannel] = mapped_column(SAEnum(ContactChannel), nullable=False)
    result:     Mapped[ContactResult]  = mapped_column(
        SAEnum(ContactResult), default=ContactResult.PENDIENTE
    )
    notes:      Mapped[str | None]    = mapped_column(String(500))
    contacted_at: Mapped[datetime]    = mapped_column(DateTime, default=datetime.utcnow)

    policy: Mapped["Policy"] = relationship(back_populates="contact_logs")

    def __repr__(self) -> str:
        return f"<ContactLog id={self.id} policy_id={self.policy_id} result={self.result}>"
