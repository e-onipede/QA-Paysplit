import pytest

from paysplit import factories
from paysplit.client import Api
from paysplit.config import settings


@pytest.fixture
def approved_user():
    """A fresh KYC-approved user with an active salary account and N600,000 income (per test)."""
    return factories.approved_user()


@pytest.fixture(scope="module")
def shared_user():
    """One approved user shared by a module's read-only / validation tests (cheaper)."""
    return factories.approved_user()


@pytest.fixture(scope="module")
def other_user():
    """A second approved user, used as the victim in access-control tests."""
    return factories.approved_user()


@pytest.fixture(scope="session")
def admin_api():
    if not settings.admin_email:
        pytest.skip("PAYSPLIT_ADMIN_EMAIL / PAYSPLIT_ADMIN_PASSWORD not set")
    api = Api()
    r = api.post("/admin/auth/login", json={"email": settings.admin_email, "password": settings.admin_password})
    assert r.status_code == 200, r.text
    api.token = r.json()["accessToken"]
    return api
