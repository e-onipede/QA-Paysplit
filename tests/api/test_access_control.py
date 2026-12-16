"""P1 authorization: user A must never read or change user B's data; customers never reach admin (FR-26, FR-29)."""
import base64
import json

import pytest

from paysplit import factories as f

pytestmark = pytest.mark.p1
N = 100
DENIED = (401, 403, 404)


@pytest.fixture(scope="module")
def victim(other_user):
    """User B with a funded wallet, a rule, transactions and a split run."""
    u = other_user
    wid = f.make_wallet(u, "victim-pot")
    rule = f.make_rule(u, wid, "fixed", 50_000 * N, 1)
    res = f.credit(u, 600_000 * N)
    return {"user": u, "wallet": wid, "rule": rule["id"], "run": res["splitRun"]["id"],
            "tx": res["transaction"]["id"], "balance": 50_000 * N}


ROUTES = [
    ("GET", "/wallets/{wallet}", None),
    ("GET", "/wallets/{wallet}/transactions", None),
    ("PATCH", "/wallets/{wallet}", {"name": "pwned"}),
    ("POST", "/wallets/{wallet}/move", {"amount": 1_000 * N}),
    ("DELETE", "/wallets/{wallet}", None),
    ("GET", "/split-rules/{rule}", None),
    ("PATCH", "/split-rules/{rule}", {"status": "paused"}),
    ("DELETE", "/split-rules/{rule}", None),
    ("GET", "/transactions/{tx}", None),
    ("GET", "/split-runs/{run}", None),
]


@pytest.mark.parametrize("method, path, body", ROUTES, ids=[f"{m} {p}" for m, p, _ in ROUTES])
def test_user_cannot_touch_another_users_resource(shared_user, victim, method, path, body):
    url = path.format(**victim)
    r = shared_user.api.request(method, url, json=body) if body else shared_user.api.request(method, url)
    assert r.status_code in DENIED, f"{method} {url} as another user -> {r.status_code}: {r.text[:200]}"


def test_victim_data_unchanged_after_attacks(shared_user, victim):
    # Runs after the parametrized attacks in file order: B's wallet, balance and rule must be intact.
    b = victim["user"].api
    w = b.get(f"/wallets/{victim['wallet']}")
    assert w.status_code == 200 and w.json()["name"] == "victim-pot"
    balances = {x["id"]: x["balance"] for x in b.get("/wallets").json()}
    assert balances[victim["wallet"]] == victim["balance"]
    assert b.get(f"/split-rules/{victim['rule']}").json()["status"] == "active"


def test_rule_cannot_target_another_users_wallet(shared_user, victim):
    r = shared_user.api.post("/split-rules", json={
        "name": "steal", "priority": 1, "destinationType": "wallet", "walletId": victim["wallet"],
        "method": "fixed", "value": 1_000 * N})
    assert r.status_code in (400, 403, 404, 422), r.text


ADMIN_ROUTES = ["/admin/overview", "/admin/users", "/admin/salary-payments", "/admin/me"]


@pytest.mark.parametrize("path", ADMIN_ROUTES)
def test_customer_token_cannot_reach_admin(shared_user, path):
    r = shared_user.api.get(path)
    assert r.status_code in (401, 403), f"customer got {r.status_code} on {path}: {r.text[:200]}"


def test_customer_cannot_read_admin_view_of_another_user(shared_user, victim):
    r = shared_user.api.get(f"/admin/users/{victim['user'].id}/verification")
    assert r.status_code in (401, 403), r.text


@pytest.mark.parametrize("path", ["/auth/me", "/wallets", "/transactions", "/salary-account", "/split-runs"])
def test_protected_routes_need_a_token(shared_user, path):
    assert shared_user.api.get(path, token="").status_code == 401


def _b64(obj) -> str:
    return base64.urlsafe_b64encode(json.dumps(obj).encode()).rstrip(b"=").decode()


def test_tampered_and_unsigned_tokens_are_rejected(shared_user, victim):
    header, payload, sig = shared_user.token.split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    claims["id"] = victim["user"].id  # impersonate B
    forged = f"{header}.{_b64(claims)}.{sig}"
    unsigned = f"{_b64({'alg': 'none', 'typ': 'JWT'})}.{_b64(claims)}."
    for tok in (forged, unsigned):
        assert shared_user.api.get("/auth/me", token=tok).status_code == 401


def test_client_cannot_set_wallet_balance_on_create(shared_user):
    """Mass assignment: unknown fields such as balance must be ignored or rejected."""
    r = shared_user.api.post("/wallets", json={"name": "free-money", "categoryId": f.SAVINGS_CATEGORY,
                                                "accentColor": "green", "balance": 999_999_999})
    assert r.status_code in (201, 400, 422)
    if r.status_code == 201:
        assert r.json()["balance"] == 0, "client-supplied balance was stored"
