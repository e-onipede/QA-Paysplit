# PaySplit QA project journal

Working log, kept step by step. Dates are 2026-12-11 (Day 1).

## Step 1 — Read the brief, PRD and API spec
- Brief: QA role, 3-day timebox, 5 deliverables (strategy, cases, automated repo, bug reports + verdict, tool writeup).
- PRD v1.2: 33 functional requirements (FR-01 to FR-33); key money rules in section 9.
- API spec at `/docs-json`: 81 operations, NestJS, JWT bearer auth, amounts in kobo.
- Found 10 places where the API spec contradicts the PRD; these became the top risks.

## Step 2 — Test strategy
- Written as a shared doc. 20 risks, 11 rated P1 (money moving wrongly or to the wrong person).
- API-first approach, depth set by risk priority, 3-day plan with daily gates.
- Tooling switched from Playwright to pytest at the user's request.

## Step 3 — Toolchain
- Python was not installed: installed Python 3.12.10 (user scope, via winget).
- Project `paysplit-qa/` with a virtual environment; pytest, httpx, python-dotenv, pytest-html, pytest-xdist, jsonschema, Pillow.

## Step 4 — Live reconnaissance (scripts/recon_*.py)
| Probe | Result |
| --- | --- |
| Signup | Code is only emailed; not in the response. Blocks automation unless an inbox can be read. |
| Password reset without code (risk R7) | Rejected (401 "requires a verified code"). Risk downgraded. |
| Disposable inbox (mail.tm) | Works: signup -> code -> verify -> password in ~15 s. Unblocks Q1. |
| Unverified user money actions (R9) | Active rule, simulated credit, Run Now, wallet move all return 403 KYC_REQUIRED. Gating holds. |
| KYC | Sandbox BVN 22222222222 passes; any JPG passes liveness; salary account active ~5 s later. Unblocks Q2. |
| Beneficiary lookup | No bank/account resolves in dev (14 tried). Beneficiary flows blocked -> new open question Q9. |
| Scenario A (brief example, wallets) | Auto split correct: N410,000 allocated, N190,000 remainder. |
| Run Now after the auto split | **Split the same salary again** (mum paid twice). First confirmed defect. |

## Step 5 — Framework
- `paysplit/mailbox.py` disposable inboxes with rate-limit back-off.
- `paysplit/client.py` thin API client that never raises (tests assert on raw responses).
- `paysplit/factories.py` builds users to any state: registered, profile, identity, approved, funded.
- `paysplit/ledger.py` independent money oracle (conservation to the kobo, no negatives, integer amounts).
- `paysplit/markers.py` `@bug(...)` = strict xfail tied to a bug ID.

## Step 6 — First P1 run
- 24 money/duplicate tests. First attempt: mail.tm returned 429 (rate limit) for most setups -> infrastructure, not product.
- Fix: exponential back-off in the mailbox helper; run with 2 workers.
- The double-split defect reproduced inside the suite: "mum was paid 200,000 naira from one salary".
- Re-run: 20 passed, 3 failed, 1 error. Triage: PS-BUG-001 (Run Now re-split), PS-BUG-003 (second
  auto split in one pay cycle), one wrong test (rules may not exceed the expected salary at creation:
  `ALLOCATION_EXCEEDS_SALARY`), one PaySplit 429 during setup (retry added to the API client).

## Step 7 — Security, validation, KYC gating and admin suites (79 tests)
- 68 passed, 3 xfailed (PS-BUG-002: draft rules blocked before KYC, at all 3 stages), 8 failed.
- All 8 failures were in rule validation and were test-design faults: a shared user's rules piled up
  until the salary cap refused everything; and the minimum fixed amount is N1.00 (100 kobo), not 1 kobo.
- Access control (24), auth and sessions (12), KYC gating and admin: all green.

## Step 8 — Isolation fix and re-run
- Rules are deleted after each validation test; rejection tests must not be rejected for the salary cap.
- The clean re-run exposed PS-BUG-004 (walletId + beneficiaryId accepted silently), which had been
  passing for the wrong reason.

- Validation re-run (2026-12-12): 29 passed, 1 xfailed (PS-BUG-004).
- The same overnight run lost the local internet connection: 17 money tests errored with
  `getaddrinfo failed` (DNS), and the run took 14.6 hours. Environment, not product. Re-ran after reconnecting.

## Step 9 — Bug reports and project guide PDF
- docs/bugs/PS-BUG-001..004.md; scripts/build_project_pdf.py builds docs/PaySplit_QA_Project_Guide.pdf.

# Day 2 — 2026-12-12

## Step 10 — Project Scope read
- Adds graded "hard parts": balanced ledger, no duplicate runs per cycle, idempotent retries, reconciliation,
  rate limiting on auth, audit log, CSV/PDF statements, data export, WCAG 2.2 AA, OpenAPI as the single source of truth.

## Step 11 — Day 2 reconnaissance (scripts/recon_day2.py)
| Probe | Result |
| --- | --- |
| CSV formula injection (=, +, @ in names and narrations) | Neutralised with a leading `'`. Good. |
| CSV format | UTF-8 BOM, WAT dates, attachment filename; filters work; from > to gives 400 INVALID_DATE_RANGE. |
| Delete a wallet holding money | 409 WALLET_NOT_EMPTY. Good. |
| Dashboard and cash-flow figures | Match the ledger. |
| Notifications | salary_received, split_completed, split_partial, kyc_approved, account issued all fire; cross-user read refused. |
| Login throttling | 10 attempts / 60 s **per IP**, across accounts; 429 + Retry-After; recovers after ~60 s. PRD sets no per-account lockout: observation, not a defect. |
| OpenAPI response schemas | 0 of 70 success responses documented → **PS-BUG-005**. |

## Step 12 — New suites (run7: 43 passed, 1 failed)
- `test_statements_and_history.py` (CSV vs history to the kobo, injection, filters, scoping, receipts, paging,
  dashboard, wallet deletion), `test_notifications.py`, `test_api_contract.py`, `test_rate_limit.py` (opt-in).
- The failure was real: impossible dates (2026-11-42, 2026-13-45, 2026-02-30) roll over instead of being
  rejected; "to 42 November" returns December transactions → **PS-BUG-006**.

## Step 13 — Front-end static scan and strategy doc
- Web and admin are Next.js (React). All 30 raw-HTML usages in both bundles are framework code; no secrets in the
  bundles; token not in localStorage. Pages behind login load lazily, so a logged-in visual pass is still needed.
- Planted non-blocking XSS probes (console.log) in a test user's wallet and rule names for that pass.
- Strategy doc moved from Playwright/TypeScript to pytest throughout (tools table, suite layout, deliverables, plan).

## Step 14 — Test-case workbook
- `scripts/test_case_data.py` (catalogue) + `scripts/build_test_cases.py` → `docs/PaySplit_Test_Cases.xlsx`:
  96 cases (83 automated functions = 155 items, 13 manual charters); results read from JUnit XML;
  summary counts are formulas, checked with pycel against independent counts (0 mismatches).

## Step 15 — Clean run 1 (full suite, 155 items)
- full1: 131 passed, 10 xfailed, 1 skipped (opt-in throttle), 13 errors/failures. All 13 were local network
  faults (DNS `getaddrinfo failed`, one "server disconnected" mid-request); the run took 3 h 15 min.
- full1b (`--lf`): 12 passed, 1 read timeout while waiting on the mail.tm inbox; full1c: that test passed.
- Combined: **144 passed, 10 expected failures (6 bugs), 1 skipped, 0 product failures.**
- Workbook rebuilt from full1 + full1b + full1c; formulas verified (0 mismatches). 13 manual charters not yet run.

## Step 16 — Tool-choice writeup
- `docs/Tool_Choice_Writeup.md`: each tool, why, what was rejected, and accepted trade-offs.
