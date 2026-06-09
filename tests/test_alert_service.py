"""
Tests de integración del AlertService.

Verifica que el resumen semanal agrupe correctamente las pólizas
según su urgencia y que los conteos sean exactos.
"""
import pytest
import pytest_asyncio
from datetime import date, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.alert_service import AlertService
from tests.conftest import create_test_client, create_test_policy

TODAY = date.today()


@pytest.mark.asyncio
class TestAlertService:

    async def test_weekly_summary_empty_portfolio(self, db: AsyncSession):
        """Sin pólizas, todos los grupos deben estar vacíos."""
        svc     = AlertService(db)
        summary = await svc.get_weekly_summary()

        assert summary.total_critical == 0
        assert summary.total_urgent   == 0
        assert summary.total_upcoming == 0
        assert summary.critical == []

    async def test_critical_policy_appears_in_summary(self, db: AsyncSession):
        """Una póliza en ventana debe aparecer en el grupo 'critical'."""
        client = await create_test_client(db)
        await create_test_policy(
            db,
            client_id     = client.id,
            expiry_date   = TODAY - timedelta(days=10),   # vencida hace 10 días
            policy_number = "POL-CRIT-001",
        )
        await db.commit()

        svc     = AlertService(db)
        summary = await svc.get_weekly_summary()

        assert summary.total_critical == 1
        assert summary.critical[0].policy.policy_number == "POL-CRIT-001"

    async def test_urgent_policy_vence_en_5_dias(self, db: AsyncSession):
        """Una póliza que vence en 5 días debe estar en 'urgent'."""
        client = await create_test_client(db)
        await create_test_policy(
            db,
            client_id     = client.id,
            expiry_date   = TODAY + timedelta(days=5),
            policy_number = "POL-URG-001",
        )
        await db.commit()

        svc     = AlertService(db)
        summary = await svc.get_weekly_summary()

        assert summary.total_urgent == 1
        assert summary.urgent[0].policy.policy_number == "POL-URG-001"
        assert summary.total_critical == 0

    async def test_upcoming_policy_vence_en_20_dias(self, db: AsyncSession):
        """Una póliza que vence en 20 días debe estar en 'upcoming'."""
        client = await create_test_client(db)
        await create_test_policy(
            db,
            client_id     = client.id,
            expiry_date   = TODAY + timedelta(days=20),
            policy_number = "POL-UPC-001",
        )
        await db.commit()

        svc     = AlertService(db)
        summary = await svc.get_weekly_summary()

        assert summary.total_upcoming == 1
        assert summary.total_urgent   == 0

    async def test_active_policy_no_aparece_en_summary(self, db: AsyncSession):
        """Una póliza vigente (más de 30 días) no debe aparecer en ningún grupo."""
        client = await create_test_client(db)
        await create_test_policy(
            db,
            client_id     = client.id,
            expiry_date   = TODAY + timedelta(days=90),
            policy_number = "POL-ACT-001",
        )
        await db.commit()

        svc     = AlertService(db)
        summary = await svc.get_weekly_summary()

        assert summary.total_critical == 0
        assert summary.total_urgent   == 0
        assert summary.total_upcoming == 0

    async def test_lost_policy_no_aparece_en_critical(self, db: AsyncSession):
        """Una póliza LOST (más de 30 días vencida) no debe estar en critical."""
        client = await create_test_client(db)
        await create_test_policy(
            db,
            client_id     = client.id,
            expiry_date   = TODAY - timedelta(days=45),  # fuera de ventana
            policy_number = "POL-LOST-001",
        )
        await db.commit()

        svc     = AlertService(db)
        critical = await svc.get_critical_policies()

        assert len(critical) == 0

    async def test_days_remaining_in_window(self, db: AsyncSession):
        """El campo days_remaining_in_window debe calcular correctamente los días."""
        client = await create_test_client(db)
        policy = await create_test_policy(
            db,
            client_id     = client.id,
            expiry_date   = TODAY - timedelta(days=10),  # vencida hace 10 días
            policy_number = "POL-WIN-001",
        )
        await db.commit()

        svc     = AlertService(db)
        summary = await svc.get_weekly_summary()

        # días restantes = 30 - 10 = 20
        assert summary.days_remaining_in_window[policy.id] == 20

    async def test_multiples_polizas_agrupacion_correcta(self, db: AsyncSession):
        """Con pólizas en distintos estados, cada una debe ir a su grupo."""
        client = await create_test_client(db)

        await create_test_policy(db, client.id, TODAY - timedelta(days=5),  "POL-A")  # critical
        await create_test_policy(db, client.id, TODAY + timedelta(days=3),  "POL-B")  # urgent
        await create_test_policy(db, client.id, TODAY + timedelta(days=25), "POL-C")  # upcoming
        await create_test_policy(db, client.id, TODAY + timedelta(days=60), "POL-D")  # active
        await create_test_policy(db, client.id, TODAY - timedelta(days=40), "POL-E")  # lost
        await db.commit()

        svc     = AlertService(db)
        summary = await svc.get_weekly_summary()

        assert summary.total_critical == 1
        assert summary.total_urgent   == 1
        assert summary.total_upcoming == 1
