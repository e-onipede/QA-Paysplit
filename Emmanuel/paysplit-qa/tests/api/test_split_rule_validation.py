"""P1 split-rule validation: values, priorities, destinations, one rule per destination (FR-14, FR-15)."""
import uuid

import pytest

from paysplit import factories as f
from paysplit.markers import bug

pytestmark = pytest.mark.p1
N = 100
REJECTED = (400, 404, 409, 422)


@pytest.fixture(autouse=True)
def clean_rules(shared_user):
    """Isolation: rules count against the expected salary, so leftovers from one test would make the
    next one fail with ALLOCATION_EXCEEDS_SALARY. Delete every rule after each test."""
    yield
    api = shared_user.api
    while True:
        rules = api.get("/split-rules", params={"limit": 100}).json()["data"]
        if not rules:
            break
        for rule in rules:
            api.delete(f"/split-rules/{rule['id']}")


def assert_rejected(r, what):
    assert r.status_code in REJECTED, f"{what} accepted: {r.status_code} {r.text[:200]}"
    assert r.json().get("code") != "ALLOCATION_EXCEEDS_SALARY", f"{what}: rejected for the wrong reason"


def rule_body(wallet_id, **over):
    body = {"name": "r", "priority": 5, "destinationType": "wallet", "walletId": wallet_id,
            "method": "fixed", "value": 1_000 * N}
    body.update(over)
    return body


@pytest.mark.parametrize("method, value", [
    ("fixed", 0), ("fixed", -1), ("fixed", 0.5), ("fixed", 99), ("fixed", "1000"), ("fixed", None),  # min fixed = N1.00 (100 kobo)
    ("percentage", 0), ("percentage", -5), ("percentage", 100.01), ("percentage", 150),
    ("percentage", 12.345),  # spec: up to 2 decimals
])
def test_invalid_allocation_value_is_rejected(shared_user, method, value):
    u = shared_user
    r = u.api.post("/split-rules", json=rule_body(f.make_wallet(u), method=method, value=value))
    assert_rejected(r, f"{method}={value!r}")


@pytest.mark.parametrize("method, value", [("fixed", 100), ("percentage", 100), ("percentage", 0.01),
                                           ("percentage", 12.5)])
def test_valid_allocation_edges_are_accepted(shared_user, method, value):
    u = shared_user
    r = u.api.post("/split-rules", json=rule_body(f.make_wallet(u), method=method, value=value))
    assert r.status_code == 201, r.text


@pytest.mark.parametrize("priority", [0, -1, 101, 1.5, "1"])
def test_out_of_range_priority_is_rejected(shared_user, priority):
    u = shared_user
    r = u.api.post("/split-rules", json=rule_body(f.make_wallet(u), priority=priority))
    assert_rejected(r, f"priority={priority!r}")


@pytest.mark.parametrize("priority", [1, 100])
def test_priority_bounds_are_accepted(shared_user, priority):
    u = shared_user
    r = u.api.post("/split-rules", json=rule_body(f.make_wallet(u), priority=priority))
    assert r.status_code == 201, r.text


def test_name_longer_than_80_chars_is_rejected(shared_user):
    u = shared_user
    r = u.api.post("/split-rules", json=rule_body(f.make_wallet(u), name="x" * 81))
    assert r.status_code in REJECTED, r.text


def test_second_rule_for_same_wallet_is_rejected(shared_user):
    u = shared_user
    wid = f.make_wallet(u)
    assert u.api.post("/split-rules", json=rule_body(wid)).status_code == 201
    r = u.api.post("/split-rules", json=rule_body(wid, name="dup"))
    assert r.status_code in REJECTED, r.text


def test_patch_cannot_move_rule_onto_destination_that_has_a_rule(shared_user):
    """FR-14: PATCH must not be a way round 'one rule per destination'."""
    u = shared_user
    w1, w2 = f.make_wallet(u), f.make_wallet(u)
    f.make_rule(u, w1, "fixed", 1_000 * N, 5)
    r2 = f.make_rule(u, w2, "fixed", 1_000 * N, 6)
    r = u.api.patch(f"/split-rules/{r2['id']}", json={"destinationType": "wallet", "walletId": w1})
    assert r.status_code in REJECTED, f"rule moved onto a wallet that already has one: {r.text[:200]}"


@pytest.mark.parametrize("case", [
    "no_destination",
    pytest.param("both_ids", marks=bug("PS-BUG-004", "walletId + beneficiaryId together is accepted silently")),
    "wrong_type",
    "unknown_wallet",
])
def test_malformed_destination_is_rejected(shared_user, case):
    u = shared_user
    wid = f.make_wallet(u)
    body = rule_body(wid)
    if case == "no_destination":
        body.pop("walletId")
    elif case == "both_ids":
        body["beneficiaryId"] = str(uuid.uuid4())
    elif case == "wrong_type":
        body["destinationType"] = "beneficiary"
    elif case == "unknown_wallet":
        body["walletId"] = str(uuid.uuid4())
    r = u.api.post("/split-rules", json=body)
    assert r.status_code in REJECTED, f"{case}: {r.status_code} {r.text[:200]}"


def test_patch_rejects_invalid_value(shared_user):
    u = shared_user
    rule = f.make_rule(u, f.make_wallet(u), "percentage", 10, 5)
    r = u.api.patch(f"/split-rules/{rule['id']}", json={"method": "percentage", "value": 250})
    assert r.status_code in REJECTED, r.text
