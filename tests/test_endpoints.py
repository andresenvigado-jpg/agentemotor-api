"""
Tests de integración de los endpoints HTTP.
Verifica que los routers responden correctamente con datos reales en DB.
"""
import pytest
from datetime import date, timedelta
from httpx import AsyncClient

TODAY = date.today()


@pytest.mark.asyncio
class TestAuthEndpoints:

    async def test_login_exitoso(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "agentemotor", "password": "agentemotor2024"},
        )
        assert response.status_code == 200
        assert "access_token" in response.json()
        assert response.json()["token_type"] == "bearer"

    async def test_login_credenciales_incorrectas(self, client: AsyncClient):
        response = await client.post(
            "/api/v1/auth/login",
            data={"username": "agentemotor", "password": "incorrecta"},
        )
        assert response.status_code == 401

    async def test_endpoint_protegido_sin_token(self, client: AsyncClient):
        response = await client.get("/api/v1/clients/")
        assert response.status_code == 401


@pytest.mark.asyncio
class TestClientEndpoints:

    async def test_crear_cliente(self, client: AsyncClient, auth_headers: dict):
        response = await client.post(
            "/api/v1/clients/",
            json={
                "full_name": "María García",
                "id_number": "1020304050",
                "phone":     "3001234567",
                "email":     "maria@test.com",
                "city":      "Medellín",
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["full_name"] == "María García"
        assert data["id_number"] == "1020304050"
        assert data["is_active"] is True

    async def test_cedula_duplicada_retorna_409(self, client: AsyncClient, auth_headers: dict):
        payload = {"full_name": "Test", "id_number": "9999999", "phone": None, "email": None, "city": None}
        await client.post("/api/v1/clients/", json=payload, headers=auth_headers)
        response = await client.post("/api/v1/clients/", json=payload, headers=auth_headers)
        assert response.status_code == 409

    async def test_listar_clientes(self, client: AsyncClient, auth_headers: dict):
        # Crear dos clientes
        for i in range(2):
            await client.post(
                "/api/v1/clients/",
                json={"full_name": f"Cliente {i}", "id_number": f"100{i}", "phone": None, "email": None, "city": None},
                headers=auth_headers,
            )
        response = await client.get("/api/v1/clients/", headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json()) == 2

    async def test_buscar_cliente_por_nombre(self, client: AsyncClient, auth_headers: dict):
        await client.post(
            "/api/v1/clients/",
            json={"full_name": "Carlos Pérez", "id_number": "55555", "phone": None, "email": None, "city": None},
            headers=auth_headers,
        )
        response = await client.get("/api/v1/clients/search?q=Carlos", headers=auth_headers)
        assert response.status_code == 200
        assert len(response.json()) >= 1
        assert response.json()[0]["full_name"] == "Carlos Pérez"


@pytest.mark.asyncio
class TestPolicyEndpoints:

    async def _crear_cliente(self, client, auth_headers):
        r = await client.post(
            "/api/v1/clients/",
            json={"full_name": "Test", "id_number": "77777", "phone": None, "email": None, "city": None},
            headers=auth_headers,
        )
        return r.json()["id"]

    async def test_crear_poliza(self, client: AsyncClient, auth_headers: dict):
        client_id = await self._crear_cliente(client, auth_headers)
        expiry    = (TODAY + timedelta(days=60)).isoformat()

        response = await client.post(
            "/api/v1/policies/",
            json={
                "client_id":     client_id,
                "policy_type":   "auto",
                "policy_number": "POL-TEST-001",
                "insurer":       "Sura",
                "expiry_date":   expiry,
                "premium":       1_200_000,
            },
            headers=auth_headers,
        )
        assert response.status_code == 201
        data = response.json()
        assert data["status"] == "active"
        assert data["policy_number"] == "POL-TEST-001"
        assert "days_to_expiry" in data
        assert "window_status" in data

    async def test_filtrar_polizas_por_estado(self, client: AsyncClient, auth_headers: dict):
        client_id = await self._crear_cliente(client, auth_headers)
        expiry    = (TODAY + timedelta(days=15)).isoformat()

        await client.post(
            "/api/v1/policies/",
            json={
                "client_id": client_id, "policy_type": "auto",
                "policy_number": "POL-FILTER", "insurer": "Sura",
                "expiry_date": expiry, "premium": 800_000,
            },
            headers=auth_headers,
        )
        response = await client.get(
            "/api/v1/policies/?status=expiring_soon",
            headers=auth_headers,
        )
        assert response.status_code == 200
        assert len(response.json()) >= 1


@pytest.mark.asyncio
class TestDashboardEndpoints:

    async def test_stats_portafolio_vacio(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/v1/dashboard/stats", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total_policies"] == 0
        assert data["conversion_rate"] == 0.0

    async def test_weekly_summary_vacio(self, client: AsyncClient, auth_headers: dict):
        response = await client.get("/api/v1/dashboard/weekly-summary", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["total_critical"] == 0
        assert data["total_urgent"]   == 0
        assert data["total_upcoming"] == 0

    async def test_health_check_publico(self, client: AsyncClient):
        """El health check no requiere autenticación."""
        response = await client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
