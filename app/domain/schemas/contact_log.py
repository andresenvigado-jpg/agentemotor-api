from datetime import datetime
from pydantic import BaseModel, Field
from app.domain.models.contact_log import ContactChannel, ContactResult


# ── Crear gestión ─────────────────────────────────────────────────────────────
class ContactLogCreate(BaseModel):
    policy_id: int           = Field(..., gt=0)
    channel:   ContactChannel = Field(..., examples=["llamada"])
    result:    ContactResult  = Field(ContactResult.PENDIENTE, examples=["interesado"])
    notes:     str | None     = Field(None, max_length=500, examples=["Cliente muy interesado, llamar el lunes"])


# ── Actualizar resultado ──────────────────────────────────────────────────────
class ContactLogUpdate(BaseModel):
    result: ContactResult | None = None
    notes:  str | None           = Field(None, max_length=500)


# ── Respuesta completa ────────────────────────────────────────────────────────
class ContactLogOut(BaseModel):
    id:           int
    policy_id:    int
    channel:      ContactChannel
    result:       ContactResult
    notes:        str | None
    contacted_at: datetime

    model_config = {"from_attributes": True}
