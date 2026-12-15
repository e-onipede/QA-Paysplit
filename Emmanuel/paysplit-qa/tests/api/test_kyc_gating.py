"""P1 verification gating: money actions are blocked by the backend until KYC is approved (FR-04 to FR-06)."""
import pytest

from paysplit import factories as f
from paysplit.markers import bug

pytestmark = pytest.mark.p1
N = 100


def money_actions(u, wallet_id):
    return {
        "create active rule": u.api.post("/split-rules", json={
            "name": "r", "priority": 1, "destinationType": "wallet", "walletId": wallet_id,
            "method": "fixed", "value": 1_000 * N, "status": "active"}),
        "simulate credit": u.api.post("/salary-account/simulate-credit", json={"amount": 600_000 * N}),
        "run now": u.api.post("/split-runs"),
        "move wallet funds": u.api.post(f"/wallets/{wallet_id}/move", json={"amount": 100}),
    }


@pytest.fixture(scope="module", params=["email_only", "profile_done", "identity_passed"])
def unverified(request):
    u = f.register()
    if request.param in ("profile_done", "identity_passed"):
        f.complete_profile(u)
    if request.param == "identity_passed":
        f.pass_identity(u)  # liveness still missing -> kycStatus in_progress
    return u


def test_money_actions_blocked_before_kyc_approval(unverified):
    wid = f.make_wallet(unverified)  # configuration is allowed before KYC (FR-06)
    results = money_actions(unverified, wid)
    allowed = {k: r.status_code for k, r in results.items() if r.status_code != 403}
    assert not allowed, f"allowed before KYC approval: {allowed}"
    assert unverified.api.get("/salary-account").json()["balance"] == 0


@bug("PS-BUG-002", "draft (paused) split rules cannot be created before KYC, contrary to FR-06")
def test_draft_rule_can_be_saved_before_kyc(unverified):
    wid = f.make_wallet(unverified)
    r = unverified.api.post("/split-rules", json={
        "name": "draft", "priority": 1, "destinationType": "wallet", "walletId": wid,
        "method": "fixed", "value": 1_000 * N, "status": "paused"})
    assert r.status_code == 201, r.text


def test_liveness_before_identity_does_not_approve():
    u = f.register()
    f.complete_profile(u)
    with open(f.ASSETS / "selfie.jpg", "rb") as fh:
        r = u.api.post("/kyc/liveness", files={"selfie": ("selfie.jpg", fh, "image/jpeg")})
    assert r.status_code in (400, 409, 422), r.text
    assert u.api.get("/kyc/status").json()["kycStatus"] != "approved"


def test_names_locked_after_kyc_approval(shared_user):
    r = shared_user.api.patch("/users/me", json={"firstName": "Changed"})
    assert r.status_code == 409 and r.json().get("code") == "NAME_LOCKED", r.text


def test_bvn_is_masked_in_status(shared_user):
    masked = shared_user.api.get("/kyc/status").json()["steps"]["identity"]["maskedIdNumber"]
    assert masked and masked.count("*") >= 7 and f.SANDBOX_BVN not in masked
