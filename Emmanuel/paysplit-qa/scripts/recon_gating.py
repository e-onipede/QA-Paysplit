"""Recon: which money actions does an UNVERIFIED (kycStatus=not_started) user get?"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paysplit.client import Api  # noqa: E402

u = json.loads(Path(__file__).with_name("last_user.json").read_text())
api = Api(token=u["token"])
SAVINGS = "748e79a9-dddf-4f0d-9a5f-2883f6a25083"


def show(label, r):
    print(f"\n== {label} [{r.status_code}]\n{r.text[:500]}")
    return r


show("PUT income", api.put("/setup/income", json={"employerName": "Acme", "monthlyAmount": 60_000_000, "paydayDay": 28}))
w = show("POST wallet", api.post("/wallets", json={"name": "Savings", "categoryId": SAVINGS, "accentColor": "green"}))
wid = w.json().get("id")
show("POST active split rule", api.post("/split-rules", json={
    "name": "Save 10%", "priority": 1, "destinationType": "wallet", "walletId": wid,
    "method": "percentage", "value": 10, "status": "active"}))
show("simulate-credit", api.post("/salary-account/simulate-credit", json={"amount": 60_000_000}))
show("Run Now", api.post("/split-runs"))
show("wallet move", api.post(f"/wallets/{wid}/move", json={"amount": 100}))
show("salary-account", api.get("/salary-account"))
show("split-rules", api.get("/split-rules"))
