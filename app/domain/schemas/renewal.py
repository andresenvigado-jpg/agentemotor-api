from datetime import date, datetime
from pydantic import BaseModel, Field, model_validator


# ── Crear renovación ──────────────────────────────────────────────────────────
class RenewalCreate(BaseModel):
    policy_id:       int        = Field(..., gt=0)
    new_expiry:      date       = Field(..., examples=["2026-12-31"])
    new_premium:     float | None = Field(None, gt=0, examples=[1_350_000])
    insurer:         str | None  = Field(None, max_length=100, examples=["Sura"])
    notes:           str | None  = Field(None, max_length=500)

    @model_validator(mode="after")
    def new_expiry_must_be_future(self) -> "RenewalCreate":
        if self.new_expiry <= date.today():
            raise ValueError("La nueva fecha de vencimiento debe ser futura")
        return self


# ── Respuesta completa ────────────────────────────────────────────────────────
class RenewalOut(BaseModel):
    id:              int
    policy_id:       int
    previous_expiry: date
    new_expiry:      date
    new_premium:     float | None
    insurer:         str | None
    notes:           str | None
    renewed_at:      datetime

    model_config = {"from_attributes": True}
