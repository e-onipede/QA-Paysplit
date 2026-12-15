"""Recon: sign up one user end to end and dump what a fresh account sees."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from paysplit.client import Api  # noqa: E402
from paysplit.config import settings  # noqa: E402
from paysplit.mailbox import Mailbox  # noqa: E402


def show(label, r):
    body = r.text[:700]
    print(f"\n== {label} [{r.status_code}]\n{body}")


api = Api()
mb = Mailbox.create()
print("inbox:", mb.address)
show("signup", api.post("/auth/signup", json={"firstName": "Ada", "lastName": "Okafor", "email": mb.address}))
code = mb.wait_for_code()
print("code:", code)
r = api.post("/auth/email/verify", json={"email": mb.address, "code": code})
show("verify", r)
setup = r.json().get("setupToken")
r = api.post("/auth/password/set", token=setup,
             json={"password": settings.user_password, "confirmPassword": settings.user_password})
show("password/set", r)
token = r.json().get("accessToken")
api.token = token
for p in ["/auth/me", "/kyc/status", "/salary-account", "/setup/progress", "/dashboard/summary",
          "/split-rules/summary", "/wallets", "/banks"]:
    show(p, api.get(p))
Path(__file__).with_name("last_user.json").write_text(json.dumps(
    {"email": mb.address, "mail_password": mb.password, "mail_token": mb.token, "token": token}, indent=2))
