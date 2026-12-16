"""Login throttling (scope §6 "rate limiting & abuse protection"; risk R14).

Observed: 10 login attempts per 60 s per client IP, across all accounts; then 429 with Retry-After.
Opt-in, because it throttles every other login from this machine for up to a minute:
    PAYSPLIT_RUN_THROTTLE=1 pytest tests/api/test_rate_limit.py -p no:xdist
"""
import os
import time

import pytest

from paysplit.client import Api

pytestmark = [pytest.mark.p2, pytest.mark.throttle,
              pytest.mark.skipif(os.getenv("PAYSPLIT_RUN_THROTTLE") != "1",
                                 reason="opt-in: set PAYSPLIT_RUN_THROTTLE=1 and run on its own")]


def test_repeated_wrong_passwords_are_throttled_then_recover(shared_user):
    anon = Api()
    wrong = {"email": shared_user.email, "password": "Wrong!Pass123"}
    statuses = [anon.post("/auth/login", json=wrong, retry_429=False) for _ in range(15)]
    codes = [r.status_code for r in statuses]
    assert 429 in codes, f"15 wrong passwords were never throttled: {codes}"
    assert set(codes[: codes.index(429)]) == {401}, codes
    limited = statuses[codes.index(429)]
    wait = int(limited.headers.get("retry-after", "60"))
    assert 0 < wait <= 900, "Retry-After missing or unreasonable"
    time.sleep(wait + 2)
    ok = anon.post("/auth/login", json={"email": shared_user.email, "password": shared_user.password}, retry_429=False)
    assert ok.status_code == 200, f"Account still blocked after Retry-After: {ok.status_code}"
