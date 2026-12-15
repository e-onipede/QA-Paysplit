"""Recon: submit the liveness selfie and see whether KYC gets approved and a salary account issued."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paysplit.client import Api  # noqa: E402

root = Path(__file__).resolve().parents[1]
u = json.loads(Path(__file__).with_name("last_user.json").read_text())
api = Api(token=u["token"])


def show(label, r):
    print(f"\n== {label} [{r.status_code}]\n{r.text[:700]}")
    return r


with open(root / "paysplit/assets/selfie.jpg", "rb") as f:
    show("liveness", api.post("/kyc/liveness", files={"selfie": ("selfie.jpg", f, "image/jpeg")}))
for i in range(6):
    r = show(f"salary-account t+{i*5}s", api.get("/salary-account"))
    if r.json().get("status") in ("active", "failed"):
        break
    time.sleep(5)
show("auth/me", api.get("/auth/me"))
