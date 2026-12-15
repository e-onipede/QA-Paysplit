"""Recon: walk the Nigeria KYC flow and record how the dev provider responds."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paysplit.client import Api  # noqa: E402

u = json.loads(Path(__file__).with_name("last_user.json").read_text())
api = Api(token=u["token"])
ids = sys.argv[1:] or ["22222222222"]


def show(label, r):
    print(f"\n== {label} [{r.status_code}]\n{r.text[:600]}")
    return r


show("profile", api.put("/kyc/profile", json={"countryCode": "NG", "phoneNumber": "8034567890"}))
for idn in ids:
    show(f"bvn {idn}", api.post("/kyc/identity/nigeria", json={"method": "bvn", "idNumber": idn}))
show("kyc status", api.get("/kyc/status"))
