"""
Tests unitarios de compute_policy_status.

Esta función es el corazón del negocio: implementa la ventana regulatoria
colombiana de 30 días. Cada caso de borde está cubierto explícitamente.
"""
import pytest
from datetime import date, timedelta
from app.services.policy_service import compute_policy_status
from app.domain.models.policy import PolicyStatus

TODAY = date.today()


class TestComputePolicyStatus:
    """Cubre todos los estados posibles y sus bordes exactos."""

    # ── ACTIVE ────────────────────────────────────────────────────────────────
    def test_active_31_days_to_expiry(self):
        expiry = TODAY + timedelta(days=31)
        assert compute_policy_status(expiry) == PolicyStatus.ACTIVE

    def test_active_far_future(self):
        expiry = TODAY + timedelta(days=365)
        assert compute_policy_status(expiry) == PolicyStatus.ACTIVE

    # ── EXPIRING_SOON ─────────────────────────────────────────────────────────
    def test_expiring_soon_exactly_30_days(self):
        """El borde de 30 días debe ser EXPIRING_SOON, no ACTIVE."""
        expiry = TODAY + timedelta(days=30)
        assert compute_policy_status(expiry) == PolicyStatus.EXPIRING_SOON

    def test_expiring_soon_15_days(self):
        expiry = TODAY + timedelta(days=15)
        assert compute_policy_status(expiry) == PolicyStatus.EXPIRING_SOON

    def test_expiring_soon_1_day(self):
        expiry = TODAY + timedelta(days=1)
        assert compute_policy_status(expiry) == PolicyStatus.EXPIRING_SOON

    def test_expiring_soon_today(self):
        """Vence hoy — aún es EXPIRING_SOON, no IN_RENEWAL_WINDOW."""
        expiry = TODAY
        assert compute_policy_status(expiry) == PolicyStatus.EXPIRING_SOON

    # ── IN_RENEWAL_WINDOW ─────────────────────────────────────────────────────
    def test_in_renewal_window_1_day_ago(self):
        """Vencida ayer — entra en la ventana crítica."""
        expiry = TODAY - timedelta(days=1)
        assert compute_policy_status(expiry) == PolicyStatus.IN_RENEWAL_WINDOW

    def test_in_renewal_window_15_days_ago(self):
        expiry = TODAY - timedelta(days=15)
        assert compute_policy_status(expiry) == PolicyStatus.IN_RENEWAL_WINDOW

    def test_in_renewal_window_exactly_30_days_ago(self):
        """Vencida hace exactamente 30 días — aún dentro de la ventana."""
        expiry = TODAY - timedelta(days=30)
        assert compute_policy_status(expiry) == PolicyStatus.IN_RENEWAL_WINDOW

    # ── LOST ──────────────────────────────────────────────────────────────────
    def test_lost_31_days_ago(self):
        """Vencida hace 31 días — fuera de la ventana, cliente perdido."""
        expiry = TODAY - timedelta(days=31)
        assert compute_policy_status(expiry) == PolicyStatus.LOST

    def test_lost_60_days_ago(self):
        expiry = TODAY - timedelta(days=60)
        assert compute_policy_status(expiry) == PolicyStatus.LOST

    def test_lost_1_year_ago(self):
        expiry = TODAY - timedelta(days=365)
        assert compute_policy_status(expiry) == PolicyStatus.LOST

    # ── Fecha personalizada (usado por scheduler y tests de migración) ─────────
    def test_custom_today_parameter(self):
        """Permite inyectar 'hoy' para simular el paso del tiempo."""
        expiry     = date(2025, 1, 15)
        fake_today = date(2025, 1, 1)   # 14 días antes → EXPIRING_SOON
        assert compute_policy_status(expiry, today=fake_today) == PolicyStatus.EXPIRING_SOON

    def test_custom_today_crosses_window(self):
        """Simula que el tiempo avanza y la póliza entra en ventana."""
        expiry       = date(2025, 3, 1)
        before_expiry = date(2025, 3, 1)   # vence hoy → EXPIRING_SOON
        after_expiry  = date(2025, 3, 2)   # venció ayer → IN_RENEWAL_WINDOW
        past_window   = date(2025, 4, 1)   # venció hace 31 días → LOST

        assert compute_policy_status(expiry, today=before_expiry) == PolicyStatus.EXPIRING_SOON
        assert compute_policy_status(expiry, today=after_expiry)  == PolicyStatus.IN_RENEWAL_WINDOW
        assert compute_policy_status(expiry, today=past_window)   == PolicyStatus.LOST
