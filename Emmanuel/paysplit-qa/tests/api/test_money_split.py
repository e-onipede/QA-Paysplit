"""P1 money correctness: split outcomes, insufficient funds, remainder, rounding (FR-15, FR-18, FR-19, FR-27)."""
import pytest

from paysplit import factories as f
from paysplit.ledger import assert_conserved

pytestmark = [pytest.mark.p1, pytest.mark.slow]

N = 100  # kobo per naira


def brief_rules(u):
    """The role brief's example: 10%, N100,000, N50,000, N200,000 in priority order 1-4."""
    spec = [("ten", "percentage", 10), ("mum", "fixed", 100_000 * N),
            ("brother", "fixed", 50_000 * N), ("save", "fixed", 200_000 * N)]
    return {name: f.make_rule(u, f.make_wallet(u, name), m, v, prio, name=name)
            for prio, (name, m, v) in enumerate(spec, start=1)}


def wallet_balances(u):
    return {w["name"]: w["balance"] for w in u.api.get("/wallets").json()}


def test_scenario_a_full_salary_is_split_exactly(approved_user):
    u = approved_user
    brief_rules(u)
    res = f.credit(u, 600_000 * N)

    assert res["autoSplit"] is True
    run = res["splitRun"]
    assert run["status"] == "completed"
    assert run["toWallets"] == 410_000 * N
    assert run["skipped"] == []
    assert wallet_balances(u) == {"ten": 60_000 * N, "mum": 100_000 * N,
                                  "brother": 50_000 * N, "save": 200_000 * N}
    assert u.api.get("/salary-account").json()["balance"] == 190_000 * N  # remainder stays (FR-19)
    assert_conserved(u.api)


def test_scenario_b_unaffordable_rule_is_skipped_not_partially_paid(approved_user):
    u = approved_user
    brief_rules(u)
    run = f.credit(u, 300_000 * N)["splitRun"]  # 50% of expected salary -> auto split

    assert run["status"] == "partial"  # PRD: Partially Completed
    assert run["toWallets"] == 180_000 * N
    assert [(s["ruleName"], s["reason"], s["amount"]) for s in run["skipped"]] == \
        [("save", "insufficient_funds", 200_000 * N)]
    assert wallet_balances(u)["save"] == 0  # skipped, never partially funded
    assert u.api.get("/salary-account").json()["balance"] == 120_000 * N
    assert_conserved(u.api)


def test_lower_priority_rule_still_runs_after_a_skip(approved_user):
    """FR-19: evaluation continues past a skipped rule against what is left."""
    u = approved_user
    f.make_rule(u, f.make_wallet(u, "big"), "fixed", 500_000 * N, 1, name="big")
    f.make_rule(u, f.make_wallet(u, "small"), "fixed", 50_000 * N, 2, name="small")
    run = f.credit(u, 400_000 * N)["splitRun"]

    assert [s["ruleName"] for s in run["skipped"]] == ["big"]
    assert wallet_balances(u) == {"big": 0, "small": 50_000 * N}
    assert_conserved(u.api)


def test_percentage_uses_original_salary_not_reduced_balance(approved_user):
    """FR-15: the percentage base does not shrink after a higher-priority rule runs."""
    u = approved_user
    f.make_rule(u, f.make_wallet(u, "first"), "fixed", 300_000 * N, 1, name="first")
    f.make_rule(u, f.make_wallet(u, "half"), "percentage", 50, 2, name="half")
    f.credit(u, 600_000 * N)

    assert wallet_balances(u)["half"] == 300_000 * N  # 50% of 600k, not 50% of the 300k left
    assert_conserved(u.api)


def test_equal_priority_runs_earlier_created_rule_first(approved_user):
    """FR-15: tie-break on creation time. Only one of the two fits, so order is observable.
    (Rules may not exceed the expected salary at creation: 300k + 300k = 600k is the maximum.)"""
    u = approved_user
    f.make_rule(u, f.make_wallet(u, "older"), "fixed", 300_000 * N, 5, name="older")
    f.make_rule(u, f.make_wallet(u, "newer"), "fixed", 300_000 * N, 5, name="newer")
    f.credit(u, 400_000 * N)  # 67% of expected salary -> auto split, room for one rule only

    assert wallet_balances(u) == {"older": 300_000 * N, "newer": 0}


def test_rules_exceeding_expected_salary_are_rejected_at_creation(approved_user):
    """Observed design: creation is refused when fixed rules would exceed the expected salary."""
    u = approved_user
    f.make_rule(u, f.make_wallet(u), "fixed", 400_000 * N, 1)
    r = u.api.post("/split-rules", json={"name": "over", "priority": 2, "destinationType": "wallet",
                                         "walletId": f.make_wallet(u), "method": "fixed",
                                         "value": 400_000 * N})
    assert r.status_code == 422 and r.json()["code"] == "ALLOCATION_EXCEEDS_SALARY", r.text


@pytest.mark.parametrize("salary_kobo", [10_000_001, 9_999_999, 333_333])
def test_rounding_never_creates_or_loses_kobo(approved_user, salary_kobo):
    """FR-19 rounding: three 33.33% rules on amounts that do not divide evenly."""
    u = approved_user
    f.set_income(u, salary_kobo)
    for i in range(3):
        f.make_rule(u, f.make_wallet(u, f"third{i}"), "percentage", 33.33, i + 1, name=f"third{i}")
    run = f.credit(u, salary_kobo)["splitRun"]

    assert run["toWallets"] <= salary_kobo
    amounts = list(wallet_balances(u).values())
    assert all(isinstance(a, int) for a in amounts), amounts
    assert len(set(amounts)) == 1, f"Same % gave different amounts: {amounts}"
    assert_conserved(u.api)


def test_paused_rule_is_not_executed(approved_user):
    u = approved_user
    f.make_rule(u, f.make_wallet(u, "active"), "fixed", 10_000 * N, 1, name="active")
    f.make_rule(u, f.make_wallet(u, "paused"), "fixed", 10_000 * N, 2, name="paused", status="paused")
    f.credit(u, 600_000 * N)

    assert wallet_balances(u) == {"active": 10_000 * N, "paused": 0}
    assert_conserved(u.api)
