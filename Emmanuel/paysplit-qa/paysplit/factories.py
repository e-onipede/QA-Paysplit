"""Builders that take a user from nothing to any state the tests need.

States: registered (email verified, password set) -> profile set -> identity passed
-> KYC approved with an active salary account -> funded.
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from .client import Api
from .config import settings
from .mailbox import Mailbox

ASSETS = Path(__file__).parent / "assets"
SAVINGS_CATEGORY = "748e79a9-dddf-4f0d-9a5f-2883f6a25083"
SANDBOX_BVN = settings.test_bvn or "22222222222"  # accepted by the dev KYC provider


@dataclass
class User:
    email: str
    password: str
    api: Api
    mailbox: Mailbox
    id: str = ""
    wallets: dict = field(default_factory=dict)

    @property
    def token(self) -> str:
        return self.api.token


def register(first: str = "Ada", last: str = "Okafor") -> User:
    """Sign up through a disposable inbox and finish setup. Returns a logged-in user."""
    mb = Mailbox.create()
    api = Api()
    r = api.post("/auth/signup", json={"firstName": first, "lastName": last, "email": mb.address})
    assert r.status_code == 201, r.text
    code = mb.wait_for_code()
    r = api.post("/auth/email/verify", json={"email": mb.address, "code": code})
    assert r.status_code == 200, r.text
    setup = r.json()["setupToken"]
    pw = settings.user_password
    r = api.post("/auth/password/set", token=setup, json={"password": pw, "confirmPassword": pw})
    assert r.status_code == 200, r.text
    api.token = r.json()["accessToken"]
    return User(mb.address, pw, api, mb, id=r.json()["user"]["id"])


def complete_profile(u: User) -> None:
    r = u.api.put("/kyc/profile", json={"countryCode": "NG", "phoneNumber": "8034567890"})
    assert r.status_code == 200, r.text


def pass_identity(u: User) -> None:
    r = u.api.post("/kyc/identity/nigeria", json={"method": "bvn", "idNumber": SANDBOX_BVN})
    assert r.status_code == 200 and r.json()["steps"]["identity"]["status"] == "passed", r.text


def pass_liveness(u: User) -> None:
    with open(ASSETS / "selfie.jpg", "rb") as f:
        r = u.api.post("/kyc/liveness", files={"selfie": ("selfie.jpg", f, "image/jpeg")})
    assert r.status_code == 200 and r.json()["kycStatus"] == "approved", r.text


def wait_salary_account_active(u: User, timeout: float = 60) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        acct = u.api.get("/salary-account").json()
        if acct["status"] == "active":
            return acct
        assert acct["status"] != "failed", acct
        time.sleep(2)
    raise TimeoutError("Salary account never became active")


def approved_user(monthly_salary_kobo: int = 60_000_000, payday: int = 28) -> User:
    """A KYC-approved user with an active salary account and income set."""
    u = register()
    complete_profile(u)
    pass_identity(u)
    pass_liveness(u)
    wait_salary_account_active(u)
    set_income(u, monthly_salary_kobo, payday)
    return u


def set_income(u: User, monthly_kobo: int, payday: int = 28) -> dict:
    r = u.api.put("/setup/income", json={"employerName": "Acme Ltd", "monthlyAmount": monthly_kobo,
                                         "paydayDay": payday})
    assert r.status_code == 200, r.text
    return r.json()


def make_wallet(u: User, name: str | None = None) -> str:
    name = name or f"W-{uuid.uuid4().hex[:6]}"
    r = u.api.post("/wallets", json={"name": name, "categoryId": SAVINGS_CATEGORY, "accentColor": "green"})
    assert r.status_code == 201, r.text
    u.wallets[name] = r.json()["id"]
    return r.json()["id"]


def make_rule(u: User, wallet_id: str, method: str, value, priority: int, name: str | None = None,
              status: str = "active") -> dict:
    r = u.api.post("/split-rules", json={
        "name": name or f"R-{uuid.uuid4().hex[:6]}", "priority": priority, "destinationType": "wallet",
        "walletId": wallet_id, "method": method, "value": value, "status": status})
    assert r.status_code == 201, r.text
    return r.json()["rule"]


def credit(u: User, amount_kobo: int, narration: str = "Salary") -> dict:
    r = u.api.post("/salary-account/simulate-credit", json={"amount": amount_kobo, "narration": narration})
    assert r.status_code == 201, r.text
    return r.json()
