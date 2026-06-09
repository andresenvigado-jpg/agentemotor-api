# Agentemotor_API

API REST para gestión de pólizas de seguros. Reemplaza el Excel de la asesora
con un sistema que implementa la ventana regulatoria colombiana de 30 días.

## Requisitos

- Python 3.12+
- Windows CMD o PowerShell

## Instalación

```cmd
cd Agentemotor_API
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Configuración

Copia `.env.example` como `.env` (ya incluido para desarrollo):

```cmd
copy .env.example .env
```

## Arranque

```cmd
fastapi dev app\main.py
```

La API queda disponible en:
- Swagger UI:  http://localhost:8000/docs
- Redoc:       http://localhost:8000/redoc
- Health:      http://localhost:8000/health

## Credenciales por defecto

```
usuario:  agentemotor
password: agentemotor2024
```

## Endpoints principales

| Método | Ruta | Descripción |
|--------|------|-------------|
| POST | `/api/v1/auth/login` | Obtener token JWT |
| GET  | `/api/v1/dashboard/weekly-summary` | Lista del lunes |
| GET  | `/api/v1/dashboard/critical` | Pólizas en ventana 30 días |
| GET  | `/api/v1/dashboard/stats` | Métricas del portafolio |
| POST | `/api/v1/clients/` | Crear cliente |
| POST | `/api/v1/policies/` | Crear póliza |
| POST | `/api/v1/contacts/` | Registrar gestión |
| POST | `/api/v1/renewals/policy/{id}` | Renovar póliza |

## Lógica de negocio — ventana Colombia

```
días para vencer > 30     → ACTIVE
días para vencer 0-30     → EXPIRING_SOON   (llamar esta semana)
vencida hace 0-30 días    → IN_RENEWAL_WINDOW  ← prioridad máxima
vencida hace > 30 días    → LOST  (nueva contratación, compite con otros)
```

El scheduler recalcula los estados cada mañana a las 7:00am hora Bogotá.
