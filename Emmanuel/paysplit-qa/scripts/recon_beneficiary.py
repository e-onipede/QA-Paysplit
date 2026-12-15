"""Recon: which bank/account combinations resolve in the dev environment?"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paysplit.client import Api  # noqa: E402

u = json.loads(Path(__file__).with_name("last_user.json").read_text())
api = Api(token=u["token"])
for bank, acct in [("058", "0123456789"), ("044", "0690000031"), ("057", "0000000000"), ("058", "0000000001")]:
    r = api.post("/beneficiaries/resolve", json={"bankCode": bank, "accountNumber": acct})
    print(bank, acct, r.status_code, r.text[:300])
