from datetime import date, datetime
from pydantic import BaseModel, Field, model_validator
from app.domain.models.policy import PolicyType, PolicyStatus


# ── Base compartida ──────────────────────────────────────────────────────────
class PolicyBase(BaseModel):
    policy_type:   PolicyType = Field(..., examples=["auto"])
    policy_number: str        = Field(..., min_length=2, max_length=60, examples=["POL-2024-001"])
    insurer:       str        = Field(..., min_length=2, max_length=100, examples=["Sura"])
    expiry_date:   date       = Field(..., examples=["2025-12-31"])
    premium:       float | None = Field(None, gt=0, examples=[1_200_000])
    notes:         str | None   = Field(None, max_length=500)


# ── Crear póliza ─────────────────────────────────────────────────────────────
class PolicyCreate(PolicyBase):
    client_id: int = Field(..., gt=0)

    @model_validator(mode="after")
    def expiry_must_be_future(self) -> "PolicyCreate":
        if self.expiry_date < date.today():
            raise ValueError("La fecha de vencimiento no puede estar en el pasado al crear una póliza")
        return self


# ── Actualizar póliza ─────────────────────────────────────────────────────────
class PolicyUpdate(BaseModel):
    insurer:     str | None   = Field(None, max_length=100)
    expiry_date: date | None  = None
    premium:     float | None = Field(None, gt=0)
    notes:       str | None   = Field(None, max_length=500)


# ── Respuesta completa ────────────────────────────────────────────────────────
class PolicyOut(PolicyBase):
    id:            int
    client_id:     int
    status:        PolicyStatus
    days_to_expiry: int          # calculado: negativo = ya venció
    window_status:  str          # mensaje legible del estado de la ventana
    created_at:    datetime
    updated_at:    datetime

    model_config = {"from_attributes": True}

    @model_validator(mode="before")
    @classmethod
    def compute_window_fields(cls, data):
        """Calcula days_to_expiry y window_status desde el ORM object."""
        if hasattr(data, "expiry_date"):
            days = (data.expiry_date - date.today()).days
            data.__dict__["days_to_expiry"] = days

            if days > 30:
                msg = f"Vigente — vence en {days} días"
            elif 0 <= days <= 30:
                msg = f"Por vencer — quedan {days} días"
            elif -30 <= days < 0:
                msg = f"Vencida hace {abs(days)} días — VENTANA ACTIVA ({30 + days} días restantes)"
            else:
                msg = f"Vencida hace {abs(days)} días — fuera de ventana"
            data.__dict__["window_status"] = msg
        return data


# ── Respuesta resumida (para listas y dashboard) ─────────────────────────────
class PolicySummary(BaseModel):
    id:             int
    client_id:      int
    policy_type:    PolicyType
    policy_number:  str
    insurer:        str
    expiry_date:    date
    status:         PolicyStatus
    days_to_expiry: int
    window_status:  str

    model_config = {"from_attributes": True}

    @model_validator(mode="before")
    @classmethod
    def compute_window_fields(cls, data):
        if hasattr(data, "expiry_date"):
            days = (data.expiry_date - date.today()).days
            data.__dict__["days_to_expiry"] = days
            if days > 30:
                msg = f"Vigente — vence en {days} días"
            elif 0 <= days <= 30:
                msg = f"Por vencer — quedan {days} días"
            elif -30 <= days < 0:
                msg = f"Vencida hace {abs(days)} días — VENTANA ACTIVA ({30 + days} días restantes)"
            else:
                msg = f"Vencida hace {abs(days)} días — fuera de ventana"
            data.__dict__["window_status"] = msg
        return data
