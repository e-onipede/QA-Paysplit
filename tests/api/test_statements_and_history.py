"""Statements, history, receipts and dashboard figures (risk R15; PRD FR-21..FR-23, FR-27; scope §5-6).

One module-scoped user is funded once. Its wallet names and narrations are hostile on purpose:
spreadsheet formulas (CSV injection) and HTML (checked again in the UI pass).
Every figure the product shows is reconciled against the independent money oracle.
"""
from __future__ import annotations

import csv
import io
import math
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from paysplit import factories as f
from paysplit.client import Api
from paysplit.ledger import all_pages, assert_conserved
from paysplit.markers import bug

pytestmark = pytest.mark.p2

WAT = timezone(timedelta(hours=1))  # Lagos, no daylight saving
# OWASP CSV-injection trigger characters. A cell that starts with one of them runs as a formula.
FORMULA_PAYLOADS = ["=1+1", "+1+1", "-1+1", "@SUM(1+1)", "\t=1+1", "\r=1+1", '=HYPERLINK("http://evil.test","x")']
DANGEROUS_START = ("=", "+", "-", "@", "\t", "\r")
TEXT_COLUMNS = ["Description", "Destination", "Category", "Narration"]


@pytest.fixture(scope="module")
def funded():
    """User with three wallets (one formula-named, one HTML-named), a full split and 7 hostile narrations."""
    u = f.approved_user()
    w_formula = f.make_wallet(u, '=HYPERLINK("http://evil.test","x")')
    w_html = f.make_wallet(u, "<img src=x onerror=alert(1)>")
    w_plain = f.make_wallet(u, "Plain")
    f.make_rule(u, w_formula, "fixed", 10_000_000, 1, name="@SUM(1+1)")
    f.make_rule(u, w_html, "percentage", 10, 2, name="<script>alert(2)</script>")
    f.make_rule(u, w_plain, "fixed", 5_000_000, 3)
    salary = f.credit(u, 60_000_000, narration="December salary")
    assert salary["splitRun"]["status"] == "completed", salary
    for p in FORMULA_PAYLOADS:  # small credits: below the auto-split threshold, so no extra runs
        f.credit(u, 100, narration=p)
    u.wallets.update(formula=w_formula, html=w_html, plain=w_plain)
    return u


def export_rows(api: Api, **params) -> list[dict]:
    r = api.get("/transactions/export", params=params)
    assert r.status_code == 200, r.text
    assert r.headers["content-type"].startswith("text/csv")
    return list(csv.DictReader(io.StringIO(r.content.decode("utf-8-sig"))))


def naira_to_kobo(text: str) -> int:
    return int(Decimal(text.replace(",", "")) * 100)


def lagos_today() -> str:
    return datetime.now(WAT).strftime("%Y-%m-%d")


# ---------- CSV statement ----------

@pytest.mark.p1
def test_csv_matches_transaction_history_to_the_kobo(funded):
    api_rows = {t["reference"]: t for t in all_pages(funded.api, "/transactions")}
    csv_rows = {r["Reference"]: r for r in export_rows(funded.api)}
    assert set(csv_rows) == set(api_rows), (
        f"Only in CSV: {set(csv_rows) - set(api_rows)}; only in API: {set(api_rows) - set(csv_rows)}")
    for ref, t in api_rows.items():
        row = csv_rows[ref]
        assert naira_to_kobo(row["Amount (NGN)"]) == t["signedAmount"], f"{ref}: CSV {row['Amount (NGN)']} vs API {t}"
        assert naira_to_kobo(row["Fee (NGN)"]) == t["fee"], ref
        assert row["Status"] == t["status"] and row["Direction"] == t["direction"], ref
        wat = datetime.fromisoformat(t["createdAt"].replace("Z", "+00:00")).astimezone(WAT)
        assert row["Date (WAT)"] == wat.strftime("%Y-%m-%d %H:%M"), f"{ref}: date not in Lagos time"


@pytest.mark.p1
def test_csv_totals_reconcile_with_balances(funded):
    """Money in minus money out on the statement equals what the user holds in the salary account."""
    snap = assert_conserved(funded.api)
    net = sum(naira_to_kobo(r["Amount (NGN)"]) for r in export_rows(funded.api))
    assert net == snap.salary_balance, f"Statement net {net} kobo, salary balance {snap.salary_balance}"


@pytest.mark.p1
@pytest.mark.parametrize("payload", FORMULA_PAYLOADS, ids=repr)
def test_csv_neutralises_formula_in_narration(funded, payload):
    rows = [r for r in export_rows(funded.api, type="salary") if r["Narration"].lstrip("'\t\r ") == payload.lstrip("\t\r")]
    assert rows, f"Credit with narration {payload!r} missing from the statement"
    cell = rows[0]["Narration"]
    assert not cell.startswith(DANGEROUS_START), f"Narration exported as a live formula: {cell!r}"


@pytest.mark.p1
def test_csv_neutralises_formula_in_every_text_column(funded):
    live = [(r["Reference"], col, r[col]) for r in export_rows(funded.api)
            for col in TEXT_COLUMNS if r[col].startswith(DANGEROUS_START)]
    assert not live, f"Cells that a spreadsheet would execute: {live}"


@pytest.mark.parametrize("params, check", [
    ({"type": "wallet"}, lambda r: r["Type"] == "Split to wallet"),
    ({"type": "salary"}, lambda r: r["Type"] == "Salary credit"),
    ({"direction": "in"}, lambda r: r["Direction"] == "in"),
    ({"direction": "out"}, lambda r: r["Direction"] == "out"),
    ({"status": "success"}, lambda r: r["Status"] == "success"),
], ids=["type=wallet", "type=salary", "direction=in", "direction=out", "status=success"])
def test_csv_filters_match_the_list_filters(funded, params, check):
    rows = export_rows(funded.api, **params)
    listed = all_pages(funded.api, "/transactions", **params)
    assert rows and all(check(r) for r in rows), f"{params}: rows outside the filter"
    assert {r["Reference"] for r in rows} == {t["reference"] for t in listed}, f"{params}: CSV and list differ"


def test_csv_date_range_today_includes_everything_tomorrow_nothing(funded):
    today = lagos_today()
    tomorrow = (datetime.now(WAT) + timedelta(days=1)).strftime("%Y-%m-%d")
    assert len(export_rows(funded.api, **{"from": today, "to": today})) == len(export_rows(funded.api))
    assert export_rows(funded.api, **{"from": tomorrow}) == []


ROLLOVER = bug("PS-BUG-006", "Impossible dates are rolled over instead of rejected")


@pytest.mark.parametrize("params, code", [
    pytest.param({"from": "2026-12-31", "to": "2026-01-01"}, "INVALID_DATE_RANGE", id="from-after-to"),
    pytest.param({"from": "31-12-2026"}, None, id="wrong-date-format"),
    pytest.param({"type": "bogus"}, None, id="unknown-type"),
    pytest.param({"to": "2026-13-45"}, None, id="month-13", marks=ROLLOVER),
    pytest.param({"to": "2026-11-42"}, None, id="november-42", marks=ROLLOVER),
    pytest.param({"from": "2026-02-30"}, None, id="february-30", marks=ROLLOVER),
])
def test_csv_rejects_bad_filters(funded, params, code):
    r = funded.api.get("/transactions/export", params=params)
    assert r.status_code == 400, f"{params}: {r.status_code} {r.text[:200]}"
    if code:
        assert r.json().get("code") == code


def test_csv_search_by_reference_returns_that_row(funded):
    ref = all_pages(funded.api, "/transactions", type="wallet")[0]["reference"]
    assert [r["Reference"] for r in export_rows(funded.api, search=ref)] == [ref]


@pytest.mark.p1
def test_csv_is_scoped_to_the_signed_in_user(funded, other_user):
    mine = {r["Reference"] for r in export_rows(funded.api)}
    theirs = {r["Reference"] for r in export_rows(other_user.api)}
    assert not mine & theirs, f"Another user's statement contains my transactions: {mine & theirs}"


def test_csv_needs_a_token():
    assert Api().get("/transactions/export").status_code == 401


def test_csv_is_served_as_a_download(funded):
    r = funded.api.get("/transactions/export")
    assert "attachment" in r.headers.get("content-disposition", "") and ".csv" in r.headers["content-disposition"]


# ---------- History, pagination and receipts ----------

def test_pagination_is_complete_and_has_no_duplicates(funded):
    total = funded.api.get("/transactions", params={"limit": 1}).json()["pagination"]["total"]
    refs, page = [], 1
    while True:
        body = funded.api.get("/transactions", params={"limit": 3, "page": page}).json()
        assert body["pagination"]["pages"] == math.ceil(total / 3)
        refs += [t["reference"] for t in body["data"]]
        if page >= body["pagination"]["pages"]:
            break
        page += 1
    assert len(refs) == total and len(set(refs)) == total, "Paging lost or repeated transactions"
    created = [t["createdAt"] for t in all_pages(funded.api, "/transactions")]
    assert created == sorted(created, reverse=True), "History is not newest first"


@pytest.mark.parametrize("params", [{"limit": 101}, {"limit": 0}, {"page": 0}, {"page": -1}],
                         ids=["limit-101", "limit-0", "page-0", "page-negative"])
def test_pagination_rejects_out_of_range(funded, params):
    assert funded.api.get("/transactions", params=params).status_code == 400


def test_page_past_the_end_is_empty(funded):
    body = funded.api.get("/transactions", params={"page": 999}).json()
    assert body["data"] == []


def test_receipt_matches_the_history_row(funded):
    for t in funded.api.get("/transactions", params={"limit": 100}).json()["data"][:4]:
        r = funded.api.get(f"/transactions/{t['id']}")
        assert r.status_code == 200
        d = r.json()
        for k in ("reference", "amount", "signedAmount", "fee", "status", "currency", "createdAt"):
            assert d[k] == t[k], f"Receipt {t['reference']}: {k} {d[k]!r} vs history {t[k]!r}"
        if t["type"] == "wallet_allocation":
            assert d["splitRuleId"], "Allocation receipt does not say which rule moved the money"


@pytest.mark.p1
def test_receipt_of_another_user_is_hidden(funded, other_user):
    tx = funded.api.get("/transactions", params={"limit": 1}).json()["data"][0]["id"]
    assert other_user.api.get(f"/transactions/{tx}").status_code in (403, 404)


# ---------- Dashboard figures ----------

@pytest.mark.p1
def test_dashboard_balances_match_the_ledger(funded):
    snap = assert_conserved(funded.api)
    d = funded.api.get("/dashboard/summary").json()
    assert d["salaryAccount"]["balance"] == snap.salary_balance
    assert d["wallets"]["total"] == snap.wallets_total
    assert d["salaryAccount"]["currency"] == "NGN"


def test_dashboard_allocation_plan_adds_up(funded):
    d = funded.api.get("/dashboard/summary").json()
    p = d["partition"]
    assert p["baselineSalary"] == d["income"]["monthlyAmount"] == 60_000_000
    assert p["toWallets"] + p["toBeneficiaries"] + p["remaining"] == p["baselineSalary"], p
    # Rules: 100,000 fixed + 10% of 600,000 + 50,000 fixed = 210,000
    assert d["splitAllocation"]["amount"] == 21_000_000 and d["splitAllocation"]["activeRules"] == 3, d["splitAllocation"]
    assert d["splitAllocation"]["percentOfSalary"] == 35


def test_dashboard_unread_count_matches_notifications(funded):
    d = funded.api.get("/dashboard/summary").json()
    assert d["unreadNotifications"] == funded.api.get("/notifications").json()["unreadCount"]


def test_cash_flow_this_month_matches_the_ledger(funded):
    snap = assert_conserved(funded.api)
    month = datetime.now(WAT).strftime("%Y-%m")
    bucket = next(b for b in funded.api.get("/dashboard/cash-flow").json()["buckets"] if b["period"] == month)
    assert bucket["inflow"] == snap.total("salary_credit")
    assert bucket["toWallets"] == snap.total("wallet_allocation")


# ---------- Wallet deletion ----------

@pytest.mark.p1
def test_wallet_with_money_cannot_be_deleted(funded):
    before = assert_conserved(funded.api).wallet_balances[funded.wallets["plain"]]
    r = funded.api.delete(f"/wallets/{funded.wallets['plain']}")
    assert r.status_code == 409 and r.json()["code"] == "WALLET_NOT_EMPTY", r.text
    assert assert_conserved(funded.api).wallet_balances[funded.wallets["plain"]] == before


def test_emptied_wallet_can_be_deleted_and_its_rule_goes_too(approved_user):
    u = approved_user
    w = f.make_wallet(u, "Temp")
    rule = f.make_rule(u, w, "fixed", 1_000_000, 1)
    f.credit(u, 60_000_000)
    assert u.api.post(f"/wallets/{w}/move", json={"amount": 1_000_000}).status_code in (200, 201)
    r = u.api.delete(f"/wallets/{w}")
    assert r.status_code in (200, 204), r.text
    assert u.api.get(f"/split-rules/{rule['id']}").status_code == 404, "Rule survived its wallet"
    assert_conserved(u.api)
