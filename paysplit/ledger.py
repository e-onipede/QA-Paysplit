"""Money oracle: independent reconciliation of a user's funds, to the exact kobo.

Invariant (wallet-only users, no beneficiary payouts):
    sum(successful salary credits) == salary balance + sum(wallet balances)
and for every wallet:
    balance == sum(allocations in) - sum(moves back to salary)
"""
from __future__ import annotations

from dataclasses import dataclass

from .client import Api


def all_pages(api: Api, path: str, **params) -> list[dict]:
    out, page = [], 1
    while True:
        body = api.get(path, params={**params, "page": page, "limit": 100}).json()
        out += body["data"]
        if page >= body["pagination"]["pages"]:
            return out
        page += 1


@dataclass
class Snapshot:
    salary_balance: int
    wallet_balances: dict[str, int]
    transactions: list[dict]

    @property
    def wallets_total(self) -> int:
        return sum(self.wallet_balances.values())

    def total(self, tx_type: str, status: str = "success") -> int:
        return sum(t["amount"] for t in self.transactions if t["type"] == tx_type and t["status"] == status)


def snapshot(api: Api) -> Snapshot:
    acct = api.get("/salary-account").json()
    wallets = {w["id"]: w["balance"] for w in api.get("/wallets").json()}
    return Snapshot(acct["balance"], wallets, all_pages(api, "/transactions"))


def assert_conserved(api: Api) -> Snapshot:
    """Fail with a readable breakdown if money was created or destroyed."""
    s = snapshot(api)
    credits = s.total("salary_credit")
    payouts = s.total("beneficiary_transfer") + s.total("beneficiary_transfer", "processing")
    held = s.salary_balance + s.wallets_total
    assert credits == held + payouts, (
        f"Money not conserved: credits={credits} but salary={s.salary_balance} + wallets={s.wallets_total}"
        f" + payouts={payouts} = {held + payouts} (diff {held + payouts - credits} kobo)")
    for t in s.transactions:
        assert isinstance(t["amount"], int), f"Non-integer kobo amount in {t['reference']}: {t['amount']}"
    assert s.salary_balance >= 0, f"Salary balance went negative: {s.salary_balance}"
    assert all(b >= 0 for b in s.wallet_balances.values()), f"Negative wallet: {s.wallet_balances}"
    return s
