"""P1 duplicate execution and automatic-split triggering (FR-08, FR-11, FR-18, FR-28)."""
from concurrent.futures import ThreadPoolExecutor

import pytest

from paysplit import factories as f
from paysplit.client import Api
from paysplit.ledger import assert_conserved
from paysplit.markers import bug

pytestmark = [pytest.mark.p1, pytest.mark.slow]

N = 100


def parallel(n, fn):
    with ThreadPoolExecutor(max_workers=n) as pool:
        return list(pool.map(lambda _: fn(), range(n)))


@bug("PS-BUG-001", "Run Now re-applies the rules to the remainder of an already-split salary")
def test_run_now_does_not_resplit_a_salary_already_split(approved_user):
    """FR-18 / 9.4: Run Now must not split the same salary payment again."""
    u = approved_user
    f.make_rule(u, f.make_wallet(u, "mum"), "fixed", 100_000 * N, 1, name="mum")
    f.credit(u, 600_000 * N)  # automatic split pays mum once
    u.api.post("/split-runs")  # user presses Run Now on the remainder

    mum = {w["name"]: w["balance"] for w in u.api.get("/wallets").json()}["mum"]
    assert mum == 100_000 * N, f"mum was paid {mum // N:,} naira from one salary"


def test_parallel_run_now_allocates_funds_once(approved_user):
    """FR-28: five simultaneous Run Now presses move the money once."""
    u = approved_user
    f.make_rule(u, f.make_wallet(u, "rent"), "fixed", 150_000 * N, 1, name="rent")
    res = f.credit(u, 200_000 * N)  # 33% of expected salary: no automatic split
    assert res["autoSplit"] is False

    calls = parallel(5, lambda: Api(token=u.token).post("/split-runs"))
    rent = {w["name"]: w["balance"] for w in u.api.get("/wallets").json()}["rent"]

    assert rent == 150_000 * N, f"statuses={[c.status_code for c in calls]}, rent got {rent // N:,}"
    assert_conserved(u.api)


def test_parallel_wallet_moves_cannot_overdraw(approved_user):
    """FR-11: duplicate move requests cannot move the same funds twice."""
    u = approved_user
    wid = f.make_wallet(u, "pot")
    f.make_rule(u, wid, "fixed", 100_000 * N, 1, name="pot")
    f.credit(u, 600_000 * N)

    calls = parallel(5, lambda: Api(token=u.token).post(f"/wallets/{wid}/move", json={"amount": 60_000 * N}))
    ok = [c for c in calls if c.status_code < 300]

    assert len(ok) == 1, f"{len(ok)} of 5 moves of N60,000 succeeded from a N100,000 wallet"
    assert_conserved(u.api)


def test_move_more_than_wallet_balance_is_rejected(approved_user):
    u = approved_user
    wid = f.make_wallet(u, "pot")
    f.make_rule(u, wid, "fixed", 10_000 * N, 1, name="pot")
    f.credit(u, 600_000 * N)

    r = u.api.post(f"/wallets/{wid}/move", json={"amount": 10_000 * N + 1})
    assert r.status_code in (400, 409, 422), r.text
    assert_conserved(u.api)


@pytest.mark.parametrize("amount", [0, -100, 0.5, 10.75])
def test_wallet_move_rejects_invalid_amounts(approved_user, amount):
    u = approved_user
    wid = f.make_wallet(u, "pot")
    f.make_rule(u, wid, "fixed", 10_000 * N, 1, name="pot")
    f.credit(u, 600_000 * N)

    r = u.api.post(f"/wallets/{wid}/move", json={"amount": amount})
    assert r.status_code in (400, 422), f"amount={amount} -> {r.status_code} {r.text}"
    assert_conserved(u.api)


@pytest.mark.parametrize("credit_kobo, expect_auto", [
    (29_999_999, False),  # just under 50% of N600,000
    (30_000_000, True),   # exactly 50%
    (30_000_001, True),
])
def test_auto_split_threshold_is_half_of_expected_salary(approved_user, credit_kobo, expect_auto):
    u = approved_user
    f.make_rule(u, f.make_wallet(u, "w"), "fixed", 1_000 * N, 1, name="w")
    assert f.credit(u, credit_kobo)["autoSplit"] is expect_auto


@bug("PS-BUG-003", "a second qualifying credit in the same pay cycle triggers a second automatic split")
def test_second_salary_in_same_month_does_not_auto_split_twice(approved_user):
    """FR-28: one pay cycle cannot be processed twice by the automatic split."""
    u = approved_user
    f.make_rule(u, f.make_wallet(u, "w"), "fixed", 100_000 * N, 1, name="w")
    first = f.credit(u, 600_000 * N)
    second = f.credit(u, 600_000 * N)

    assert first["autoSplit"] is True
    assert second["autoSplit"] is False, "the same pay cycle was split automatically twice"


@pytest.mark.parametrize("amount", [0, -100, 0.5])
def test_simulated_credit_rejects_invalid_amounts(shared_user, amount):
    r = shared_user.api.post("/salary-account/simulate-credit", json={"amount": amount})
    assert r.status_code in (400, 422), f"amount={amount} -> {r.status_code} {r.text}"
