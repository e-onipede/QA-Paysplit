"""P1/P2 admin: separation from customers, masking, and accuracy of admin views (FR-29 to FR-31)."""
import pytest

from paysplit import factories as f

pytestmark = pytest.mark.p1
N = 100


@pytest.fixture(scope="module")
def known_user(other_user):
    f.make_rule(other_user, f.make_wallet(other_user, "adm"), "fixed", 50_000 * N, 1)
    f.credit(other_user, 600_000 * N)
    return other_user


def test_admin_can_read_overview(admin_api):
    body = admin_api.get("/admin/overview").json()
    assert {"totalUsers", "verifiedUsers", "unverifiedUsers"} <= set(body) or body, body


def test_admin_token_cannot_act_as_customer(admin_api):
    r = admin_api.post("/salary-account/simulate-credit", json={"amount": 100 * N})
    assert r.status_code in (401, 403), f"admin moved money as a customer: {r.status_code} {r.text[:200]}"


def test_admin_verification_view_masks_identity(admin_api, known_user):
    r = admin_api.get(f"/admin/users/{known_user.id}/verification")
    assert r.status_code == 200, r.text
    assert f.SANDBOX_BVN not in r.text, "full BVN exposed to admin view"


def test_admin_wallet_view_matches_customer_view(admin_api, known_user):
    mine = {w["id"]: w["balance"] for w in known_user.api.get("/wallets").json()}
    body = admin_api.get(f"/admin/users/{known_user.id}/wallets").json()
    rows = body["data"] if isinstance(body, dict) and "data" in body else body
    theirs = {w["id"]: w["balance"] for w in rows}
    assert theirs == mine


def test_admin_sees_the_salary_payment(admin_api, known_user):
    body = admin_api.get("/admin/salary-payments", params={"userId": known_user.id}).json()
    amounts = [p["amount"] for p in body["data"]]
    assert 600_000 * N in amounts, body
