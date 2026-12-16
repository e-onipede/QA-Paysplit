# PaySplit QA — automated API test suite

Risk-based automated tests for PaySplit (salary-splitting fintech), written for the
Talent Nation QA assessment. Tests run against the hosted dev API and judge behaviour
against PRD v1.2 (requirement IDs FR-xx are cited in each test docstring).

## Submission contents

| Deliverable (from the brief) | Where |
| --- | --- |
| Test plan / strategy | [docs/Test_Strategy.md](docs/Test_Strategy.md) |
| Test-case set | [docs/PaySplit_Test_Cases.xlsx](docs/PaySplit_Test_Cases.xlsx) |
| Automated test repository | this repository: `tests/`, `paysplit/` (run instructions below) |
| Bug reports | [docs/bugs/](docs/bugs/) — PS-BUG-001 to PS-BUG-006 |
| Test summary report and quality verdict | [docs/Test_Summary_Report.md](docs/Test_Summary_Report.md) — verdict: No-go |
| Tool-choice writeup | [docs/Tool_Choice_Writeup.md](docs/Tool_Choice_Writeup.md) |

## What it covers

| Suite | Risk | What it proves |
| --- | --- | --- |
| `tests/api/test_money_split.py` | P1 money | Splits reconcile to the kobo; insufficient funds skip, never partially pay; percentage base; priority tie-break; rounding |
| `tests/api/test_duplicates_and_scheduling.py` | P1 duplicates | Run Now cannot re-split a salary; parallel Run Now / wallet moves move money once; auto-split trigger threshold; one auto split per pay cycle |
| `tests/api/test_split_rule_validation.py` | P1 rules | Invalid values, priorities, destinations rejected; one rule per destination, including via PATCH |
| `tests/api/test_access_control.py` | P1 security | User A cannot read/change user B's data; customers cannot reach admin; forged tokens rejected; no mass assignment |
| `tests/api/test_auth_sessions.py` | P1 security | Logout and password change revoke tokens; code lockout; password rules; no account enumeration |
| `tests/api/test_kyc_gating.py` | P1 gating | No money action before KYC approval, at every KYC stage; masking |
| `tests/api/test_admin.py` | P1 admin | Admin views are masked, accurate, and admin tokens cannot act as customers |
| `tests/api/test_statements_and_history.py` | P1/P2 statements | CSV statement equals history to the kobo; no live spreadsheet formulas; filters, dates, user scoping; receipts; paging; dashboard and cash-flow figures equal the ledger; funded wallets cannot be deleted |
| `tests/api/test_notifications.py` | P2 notifications | Money received, split complete and split partial are notified; read state; no cross-user access |
| `tests/api/test_api_contract.py` | P2 contract | The published OpenAPI spec lists the money endpoints, protects every private route, and documents responses |
| `tests/api/test_rate_limit.py` | P2 abuse | Login throttling (opt-in: `PAYSPLIT_RUN_THROTTLE=1`, run alone; it throttles this machine's logins for a minute) |

## How it works

- **Real users per test.** `paysplit/factories.py` drives a user from nothing to any state:
  signup -> email code -> password -> profile -> BVN -> liveness -> active salary account -> funded.
- **Email codes** are read from disposable mail.tm inboxes (`paysplit/mailbox.py`), with back-off on rate limits.
- **KYC** uses the dev provider's sandbox BVN `22222222222` and a generated selfie (`paysplit/assets/selfie.jpg`).
- **Money** enters only through `POST /salary-account/simulate-credit` (the dev hook).
- **Money oracle.** `paysplit/ledger.py::assert_conserved` checks, independently of what the
  app reports, that credits == salary balance + wallet balances (+ payouts), in integer kobo, with no negatives.
- **Known defects** are marked `@bug("PS-BUG-00x", ...)` (strict xfail): the suite stays green on
  everything else, and turns red the moment a defect is fixed or behaviour changes.

## Run it

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env   # add the admin credentials from the brief
.venv\Scripts\python -m pytest -n 2 --dist loadfile --html=reports/report.html --self-contained-html
```

- `-m p1` runs only P1 risks. `-n 2` runs two workers; more workers hit mail.tm's rate limit.
- A full run creates ~60 users and takes roughly 10–15 minutes, mostly KYC and email waits.
- Test-case workbook: `python scripts/build_test_cases.py reports/<run>.xml` rebuilds
  `docs/PaySplit_Test_Cases.xlsx` (catalogue in `scripts/test_case_data.py`, results from JUnit XML).
- Bug reports: `docs/bugs/PS-BUG-*.md`. Spec snapshot: `docs/api/openapi.json`.

## Limits

- Beneficiary tests are blocked: no bank/account combination resolves in dev (open question Q9),
  so money tests use wallets. External transfer retry/failure paths cannot be forced.
- One shared dev environment: admin-wide totals can move because of other testers.
