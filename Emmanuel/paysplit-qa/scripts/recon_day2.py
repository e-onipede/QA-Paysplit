"""Recon (Day 2): CSV export, dashboard, notifications, receipts, wallet deletion, login throttling.

Creates one fresh approved user, plants formula-like and HTML-like names, credits a salary and
prints what each endpoint returns. Saves the user to last_user.json for follow-up probes.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paysplit import factories as f  # noqa: E402
from paysplit.client import Api  # noqa: E402


def show(label, r, n=1500):
    print(f"\n== {label} [{r.status_code}] {r.headers.get('content-type', '')}\n{r.text[:n]}")
    return r


u = f.approved_user()
Path(__file__).with_name("last_user.json").write_text(json.dumps(
    {"email": u.email, "password": u.password, "token": u.token, "id": u.id}))
print("user", u.email)

formula = f.make_wallet(u, '=HYPERLINK("http://evil.test","x")')
html = f.make_wallet(u, '<img src=x onerror=alert(1)>')
plain = f.make_wallet(u, "Plain")
f.make_rule(u, formula, "fixed", 10_000_000, 1, name="@SUM(1+1)")
f.make_rule(u, html, "percentage", 10, 2, name="<script>alert(2)</script>")
f.make_rule(u, plain, "fixed", 5_000_000, 3)
show("credit 600k", u.api.post("/salary-account/simulate-credit",
                               json={"amount": 60_000_000, "narration": "+cmd|' /C calc'!A0"}), 2500)
time.sleep(3)

show("transactions", u.api.get("/transactions", params={"limit": 20}), 3000)
exp = show("export csv", u.api.get("/transactions/export"), 3000)
print("content-disposition:", exp.headers.get("content-disposition"))
show("export type=wallet", u.api.get("/transactions/export", params={"type": "wallet"}), 1200)
show("export from>to", u.api.get("/transactions/export", params={"from": "2026-12-31", "to": "2026-01-01"}), 600)
show("export bad date", u.api.get("/transactions/export", params={"from": "31-12-2026"}), 600)
show("dashboard summary", u.api.get("/dashboard/summary"), 2500)
show("cash flow", u.api.get("/dashboard/cash-flow"), 1200)
show("notifications", u.api.get("/notifications", params={"limit": 20}), 3000)
txs = u.api.get("/transactions", params={"limit": 1}).json()
first = (txs.get("data") or [{}])[0]
if first.get("id"):
    show("tx detail", u.api.get(f"/transactions/{first['id']}"), 2000)
show("delete funded wallet", u.api.delete(f"/wallets/{plain}"), 600)
show("wallets after", u.api.get("/wallets"), 1500)
show("transactions page 2 limit 2", u.api.get("/transactions", params={"limit": 2, "page": 2}), 800)
show("transactions limit 101", u.api.get("/transactions", params={"limit": 101}), 400)

# Login throttling on our own account: 12 wrong passwords, then the right one.
anon = Api()
codes = []
for _ in range(12):
    r = anon.post("/auth/login", json={"email": u.email, "password": "Wrong!Pass123"}, retry_429=False)
    codes.append(r.status_code)
print("\nwrong-password statuses:", codes)
show("right password after", anon.post("/auth/login", json={"email": u.email, "password": u.password},
                                       retry_429=False), 300)
