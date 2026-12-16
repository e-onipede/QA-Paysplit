"""In-app notifications on money and verification events (PRD notifications FRs; scope §6)."""
from __future__ import annotations

import time

import pytest

from paysplit import factories as f

pytestmark = pytest.mark.p2


def feed(u, **params) -> dict:
    r = u.api.get("/notifications", params={"limit": 50, **params})
    assert r.status_code == 200, r.text
    return r.json()


def wait_for(u, ntype: str, timeout: float = 20) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        hit = [n for n in feed(u)["data"] if n["type"] == ntype]
        if hit:
            return hit[0]
        time.sleep(2)
    raise AssertionError(f"No {ntype!r} notification; got {[n['type'] for n in feed(u)['data']]}")


def test_verification_and_account_notifications(approved_user):
    types = {n["type"] for n in feed(approved_user)["data"]}
    assert {"kyc_approved", "salary_account_issued"} <= types, types


@pytest.mark.p1
def test_full_split_notifies_salary_received_and_split_completed(approved_user):
    u = approved_user
    f.make_rule(u, f.make_wallet(u), "fixed", 10_000_000, 1)
    res = f.credit(u, 60_000_000)
    received = wait_for(u, "salary_received")
    assert received["data"]["transactionId"] == res["transaction"]["id"]
    assert "600,000.00" in received["body"]
    done = wait_for(u, "split_completed")
    assert done["data"]["splitRunId"] == res["splitRun"]["id"]
    assert "100,000.00" in done["body"], done["body"]


@pytest.mark.p1
def test_partial_split_notifies_split_partial(approved_user):
    u = approved_user
    f.make_rule(u, f.make_wallet(u), "fixed", 40_000_000, 1)
    f.make_rule(u, f.make_wallet(u), "fixed", 10_000_000, 2)
    res = f.credit(u, 30_000_000)
    assert res["splitRun"]["status"] == "partial"
    n = wait_for(u, "split_partial")
    assert n["data"]["splitRunId"] == res["splitRun"]["id"]
    assert not [x for x in feed(u)["data"] if x["type"] == "split_completed"], "Partial run reported as complete"


def test_read_one_and_read_all_update_the_unread_count(approved_user):
    u = approved_user
    before = feed(u)
    assert before["unreadCount"] == len([n for n in before["data"] if not n["read"]]) > 0
    first = before["data"][0]["id"]
    assert u.api.post(f"/notifications/{first}/read").status_code in (200, 201)
    after = feed(u)
    assert after["unreadCount"] == before["unreadCount"] - 1
    assert next(n for n in after["data"] if n["id"] == first)["readAt"]
    assert first not in {n["id"] for n in feed(u, unreadOnly="true")["data"]}
    assert u.api.post("/notifications/read-all").status_code in (200, 201)
    assert feed(u)["unreadCount"] == 0 and feed(u, unreadOnly="true")["data"] == []


@pytest.mark.p1
def test_cannot_mark_another_users_notification(approved_user, other_user):
    nid = feed(approved_user)["data"][0]["id"]
    before = feed(approved_user)["unreadCount"]
    assert other_user.api.post(f"/notifications/{nid}/read").status_code in (403, 404)
    assert feed(approved_user)["unreadCount"] == before


def test_unknown_notification_id(approved_user):
    r = approved_user.api.post("/notifications/00000000-0000-0000-0000-000000000000/read")
    assert r.status_code == 404, r.text
    assert approved_user.api.post("/notifications/not-a-uuid/read").status_code in (400, 404)
