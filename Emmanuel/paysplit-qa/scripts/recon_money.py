"""Recon: scenario A with wallets only (10%, N100k, N50k, N200k on a N600k salary)."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paysplit.client import Api  # noqa: E402

u = json.loads(Path(__file__).with_name("last_user.json").read_text())
api = Api(token=u["token"])
SAVINGS = "748e79a9-dddf-4f0d-9a5f-2883f6a25083"


def show(label, r, n=1500):
    print(f"\n== {label} [{r.status_code}]\n{r.text[:n]}")
    return r


rules = [("Ten percent", "percentage", 10), ("Mum", "fixed", 10_000_000),
         ("Brother", "fixed", 5_000_000), ("Save", "fixed", 20_000_000)]
existing = {w["name"]: w["id"] for w in api.get("/wallets").json()}
for prio, (name, method, value) in enumerate(rules, start=1):
    wid = existing.get(name) or api.post("/wallets", json={"name": name, "categoryId": SAVINGS,
                                                            "accentColor": "green"}).json()["id"]
    show(f"rule {name}", api.post("/split-rules", json={
        "name": name, "priority": prio, "destinationType": "wallet", "walletId": wid,
        "method": method, "value": value}), 400)
show("summary", api.get("/split-rules/summary"))
show("simulate-credit 600k", api.post("/salary-account/simulate-credit",
                                      json={"amount": 60_000_000, "narration": "Dec salary"}))
time.sleep(5)
show("salary-account", api.get("/salary-account"), 400)
runs = show("split-runs", api.get("/split-runs"))
data = runs.json().get("data") or []
if data:
    show("run detail", api.get(f"/split-runs/{data[0]['id']}"), 4000)
show("wallets", api.get("/wallets"))
show("transactions", api.get("/transactions", params={"limit": 20}), 3000)
show("Run Now after auto split", api.post("/split-runs"))
