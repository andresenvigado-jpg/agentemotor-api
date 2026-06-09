from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


# ── Base compartida ──────────────────────────────────────────────────────────
class ClientBase(BaseModel):
    full_name: str      = Field(..., min_length=2, max_length=120, examples=["María García"])
    id_number: str      = Field(..., min_length=3, max_length=20,  examples=["1020304050"])
    phone:     str | None = Field(None, max_length=20,  examples=["3001234567"])
    email:     EmailStr | None = Field(None, examples=["maria@correo.com"])
    city:      str | None = Field(None, max_length=80,  examples=["Medellín"])
    notes:     str | None = Field(None, max_length=500)


# ── Crear cliente ────────────────────────────────────────────────────────────
class ClientCreate(ClientBase):
    pass


# ── Actualizar cliente (todos los campos opcionales) ─────────────────────────
class ClientUpdate(BaseModel):
    full_name: str | None = Field(None, min_length=2, max_length=120)
    phone:     str | None = Field(None, max_length=20)
    email:     EmailStr | None = None
    city:      str | None = Field(None, max_length=80)
    notes:     str | None = Field(None, max_length=500)
    is_active: bool | None = None


# ── Respuesta completa ───────────────────────────────────────────────────────
class ClientOut(ClientBase):
    id:         int
    is_active:  bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Respuesta resumida (para listas) ─────────────────────────────────────────
class ClientSummary(BaseModel):
    id:        int
    full_name: str
    id_number: str
    phone:     str | None
    city:      str | None
    is_active: bool

    model_config = {"from_attributes": True}
