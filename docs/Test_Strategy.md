# PaySplit — Test Strategy

Dec 11, 2026 · @Paul Erubami

## Purpose and test basis

This strategy sets out how PaySplit will be tested over three days to reach a go / no-go verdict on whether it is correct, secure and robust enough to move people's salaries. Effort goes first to the places where money can be lost, created, duplicated or exposed to the wrong person.

**Objectives**

1. Show whether every naira of salary is accounted for after each split, move and transfer.
2. Find defects in split-rule validation, priority, insufficient-funds handling and rounding.
3. Prove or disprove that splits and transfers can run twice for the same funds.
4. Confirm that unverified users cannot move money, by calling the API directly, not only through the UI.
5. Confirm that one user cannot read or change another user's data, and that customers cannot reach admin functions.
6. Leave behind an automated suite that re-checks the highest-risk behaviour on demand.

**Test basis** (what "expected behaviour" is judged against)

| Source | Version | Used for |
| --- | --- | --- |
| PaySplit PRD | v1.2 | Acceptance criteria FR-01 to FR-33, business rules (section 9), non-functional rules (section 11) |
| PaySplit API spec (Swagger, `/docs-json`) | 1.0, OpenAPI 3.0, 81 operations | Endpoint contracts, field constraints, documented status codes |
| QA role brief | 0.1 draft | Required deliverables and focus areas |
| Reference web app, admin app and Android APK | Dev build | System under test |

Where the PRD and the API spec disagree, the PRD is treated as the requirement and the difference is logged as a defect or an open question.

## Scope

The backend API is the main test surface, because every money rule and access check must be enforced there (FR-06, FR-26). The web, admin and mobile apps are tested for the critical journeys and for whether they show money and statuses truthfully.

**In scope**

| Area | API endpoints | PRD | Depth |
| --- | --- | --- | --- |
| Split execution: automatic and Run Now | `/split-runs`, `/salary-account/simulate-credit` | FR-15, FR-18, FR-19, FR-20, FR-28 | Deep |
| Split rules | `/split-rules` | FR-14 to FR-17 | Deep |
| Wallets and moving money back | `/wallets`, `/wallets/{id}/move` | FR-09 to FR-11 | Deep |
| Beneficiaries and transfers | `/beneficiaries`, `/banks` | FR-12, FR-13, FR-28 | Deep |
| Ledger, balances and reporting | `/transactions`, `/dashboard`, `/salary-account` | FR-21 to FR-23, FR-27 | Deep |
| Authentication and sessions | `/auth/*` | FR-01, FR-26, FR-29 | Deep |
| Authorization (user to user, user to admin) | All `{id}` routes, `/admin/*` | FR-26, FR-29 | Deep |
| KYC and verification gating | `/kyc/*`, `/salary-account/identity` | FR-03 to FR-06 | Medium |
| Income and expected payday | `/setup/income` | FR-08 | Medium |
| Admin views | `/admin/*` | FR-30 to FR-33 | Medium |
| Profile, settings, notifications | `/users/me/*`, `/notifications` | FR-24, FR-25 | Light |
| Web app critical journeys | UI | FR-02, FR-21 | Medium |
| Android app critical journeys | APK | FR-21, section 11.3 | Light |

**Out of scope**

- Features the PRD excludes from v1 (section 6.2), such as weekly schedules or funding wallets from outside.
- Real payment-provider and KYC-provider behaviour. Payments go through the simulated credit flow; KYC uses whatever test identities the dev environment accepts.
- Load and performance testing beyond small concurrency bursts aimed at duplicate execution.
- Formal accessibility audit and full cross-browser matrix. Chrome is the primary browser.
- Penetration testing of the hosting infrastructure. Application-level security tests are in scope.

## Risk assessment

Eleven of the twenty risks below are rated P1, and all eleven concern money moving wrongly or to the wrong person. Priority combines likelihood and impact. Likelihood is raised wherever the API spec already contradicts the PRD or lacks a safeguard the PRD requires.

| ID | Risk | Why it is likely | Impact if it happens | Priority | PRD |
| --- | --- | --- | --- | --- | --- |
| R1 | The same funds are split twice: parallel Run Now calls, Run Now right after an automatic split, or a repeated credit event | No idempotency key on any money-moving endpoint | Money created or paid out twice | P1 Critical | FR-18, FR-28 |
| R2 | Allocations plus remainder do not add up to the salary, because of rounding or fractional kobo | Percentages allow 2 decimals; amounts are untyped numbers | Money lost or created; ledger out of balance | P1 Critical | FR-19, FR-27 |
| R3 | Percentage rules use the wrong base | Spec says Run Now uses the current balance; PRD says the original salary | Every percentage allocation is wrong | P1 Critical | FR-15 |
| R4 | Invalid rules are accepted: over 100%, total above salary, zero, negative, fractional kobo, priority out of range | Spec gives no min/max on `value`; priority range differs (1–10 vs 1–100) | Unpredictable or harmful payouts | P1 Critical | FR-14, FR-15 |
| R5 | A rule that cannot be fully funded is partly paid, or the account goes below zero | Insufficient-funds logic is complex and order-dependent | Overdraft or broken user instructions | P1 Critical | FR-19 |
| R6 | Moving money from a wallet exceeds its balance or happens twice on retry | No idempotency key on `/wallets/{id}/move` | Money created | P1 Critical | FR-11 |
| R7 | Account takeover through password reset | `/auth/password/reset` takes only email and new password, with no code or token | Full loss of the account and its money | P1 Critical | FR-26 |
| R8 | A user reads or changes another user's data, or points a rule at another user's wallet | 20+ routes take an `{id}`; rule bodies take `walletId` and `beneficiaryId` | Data leak; money sent to the wrong place | P1 Critical | FR-26 |
| R9 | An unverified user moves money | New rules default to `active`; there is no Draft status in the API | Regulatory breach | P1 Critical | FR-06 |
| R10 | A customer reaches admin functions, or admin views show unmasked identity or account data | Admin and customer share one API and one token format | Platform-wide data leak | P1 Critical | FR-29, FR-31 |
| R11 | The automatic split runs twice in a pay cycle, does not run, or runs on a non-salary credit | Trigger rule is a credit of at least 50% of expected salary | Double payout or missed obligations | P1 Critical | FR-08, FR-18 |
| R12 | A failed or stuck beneficiary transfer leaves a wrong balance or a misleading status | Transfers can stay in `processing` | Users act on false information | P2 High | FR-23, FR-28 |
| R13 | A destination ends up with two rules | `PATCH /split-rules/{id}` can change the destination | Double allocation to one destination | P2 High | FR-14 |
| R14 | Sessions survive logout or password change; the 6-digit code can be brute-forced | Common defect class; lockout is the only stated control | Account takeover | P2 High | FR-01, FR-26 |
| R15 | Dashboard, history and CSV totals disagree with each other; CSV opens with live formulas | Many views compute totals separately | Loss of trust; spreadsheet injection | P2 High | FR-21 to FR-23 |
| R16 | Deleting a wallet, beneficiary or rule loses history or money | Deletes cascade to rules | Lost audit trail or funds | P2 High | FR-09, FR-12, FR-17 |
| R17 | Script or oversized input in names, narrations and uploads | Free-text fields shown in several apps | Stored XSS; service errors | P2 High | FR-26 |
| R18 | KYC steps can be skipped or repeated out of order; names change after approval | Multi-step flow across several endpoints | Unverified identity treated as verified | P2 High | FR-04, FR-05 |
| R19 | Expected payday is wrong for short months | Day 29–31 handling | Wrong dates shown | P3 Medium | FR-08 |
| R20 | Required features are missing: PDF statements, receipts, admin pay-in, admin password reset, Draft rules | Not present in the API spec | Release criteria not met | P3 Medium | FR-22, FR-23, FR-29, FR-32 |

## Test approach

Testing is API-first and risk-weighted: the risk priority decides how deep each area goes, what gets automated and when it is tested.

**How depth follows risk**

| Priority | Test design | Automation | Exploratory time | When |
| --- | --- | --- | --- | --- |
| P1 | Full boundary, negative and state-transition sets; concurrency tests | Every key check automated against the API | Dedicated session per risk | Day 1 and Day 2 |
| P2 | Designed cases for the main negative paths | Where it costs little once P1 is done | Shared sessions | Day 2 |
| P3 | One confirming check | None | Only if time remains | Day 3 |

**Test types**

- **Functional API tests:** each endpoint's contract, validation and documented status codes, using fresh users created for each test.
- **Money-reconciliation tests:** fund an account, run splits and moves, then check balances, transactions and run records agree to the exact kobo (section 5).
- **Concurrency tests:** fire 2 to 10 identical money-moving requests at the same moment and check that funds move once.
- **Security tests:** authentication, session lifetime, authorization between users and between user and admin, input validation, sensitive-data masking. Guided by the OWASP API Security Top 10.
- **End-to-end UI tests:** signup through first split on the web app, admin views of that user's split, and a smoke pass on Android.
- **Exploratory sessions:** 60 to 90 minute timed sessions with a written charter per P1 area. Findings feed new automated checks.
- **Cross-view consistency:** the same money shown on the dashboard, transaction list, CSV export, wallet detail and admin views must match.

**Design techniques**

- **Boundary value analysis** on every amount, percentage, priority, payday and length limit (for example priority 0, 1, 10, 11, 100, 101).
- **Equivalence partitioning** on input types: integers, decimals, negatives, strings, null, missing fields, extra fields.
- **Decision tables** for split runs: rule method × funds available × rule status × destination status × user KYC state.
- **State-transition testing** for KYC status, salary-account status, rule status (active / paused) and transfer status (processing / successful / failed).
- **Oracle by invariant:** instead of only checking single responses, assert that money is conserved across every account after each step.

## Focus-area test design

Each focus area from the brief has a fixed oracle, so a result is judged against a rule rather than against what the app happens to show.

### Money correctness (R2, R5, R15)

After every credit, split, move and transfer, a user's money must be conserved. All amounts are in kobo, so every check is exact, with no tolerance.

```latex
\text{Credits}_{\text{total}} = B_{\text{salary}} + \sum_{w} B_{w} + \sum_{t \in \text{payouts}} a_t
```

Here B is a balance (the salary account, then each wallet w) and a is the amount of each beneficiary payout that succeeded or is still processing. Two more invariants are checked per step: a wallet balance equals the total allocated to it minus the total moved back, and a split run reduces the salary balance by exactly the sum of its allocations.

**Reference scenario A: enough funds** (the brief's example, rules in priority order)

| Priority | Rule | Requested (₦) | Expected result |
| --- | --- | --- | --- |
| 1 | 10% to a wallet | 60,000 | Allocated |
| 2 | Fixed to mother (beneficiary) | 100,000 | Allocated |
| 3 | Fixed to brother (beneficiary) | 50,000 | Allocated |
| 4 | Fixed to savings (wallet) | 200,000 | Allocated |
|  | **Salary ₦600,000** | **410,000** | **Remainder ₦190,000 stays in the salary account; run Successful** |

**Reference scenario B: same rules, salary ₦300,000**

| Priority | Rule | Requested (₦) | Available before (₦) | Expected result |
| --- | --- | --- | --- | --- |
| 1 | 10% to a wallet | 30,000 | 300,000 | Allocated |
| 2 | Fixed to mother | 100,000 | 270,000 | Allocated |
| 3 | Fixed to brother | 50,000 | 170,000 | Allocated |
| 4 | Fixed to savings | 200,000 | 120,000 | Skipped — Insufficient Funds |
|  |  | **180,000** |  | **Remainder ₦120,000; run Partially Completed** |

Further conditions: percentages that leave a fraction of a kobo (for example 33.33% of ₦100,000.01), three rules of 33.33% each, a 100% rule, fixed amounts of 1 kobo, and amounts above JavaScript's safe-integer limit. Rounding must be consistent and must never allocate more than is available (FR-19).

### Split rules (R3, R4, R13)

- **Value:** 0, negative, 0.001, 100.00, 100.01, 150, a fixed amount larger than the salary, decimal kobo, a string, null.
- **Totals:** percentages adding to more than 100%; fixed rules adding to more than the expected salary. The PRD allows over-allocation but requires lower-priority rules to be skipped at run time, so both the create response and the run result are checked.
- **Priority:** 0, 1, 10, 11, 100, 101, a decimal, equal priorities (earlier-created rule must run first).
- **Destination:** both `walletId` and `beneficiaryId` sent, neither sent, an ID that does not match `destinationType`, a deleted or paused destination, another user's destination, a second rule for the same destination by create and by PATCH.
- **Percentage base:** run with an existing balance in the salary account and confirm whether percentages use the credited salary (PRD) or the current balance (spec).

### Transfers and duplicates (R1, R6, R12)

- Send the same Run Now request 2, 5 and 10 times in parallel; exactly one run may allocate.
- Run Now immediately after an automatic split; it must find no unallocated salary funds to split.
- Send the same wallet move in parallel with a total larger than the balance; the balance must never go below zero.
- Repeat a simulated credit with the same amount and narration; check whether it creates one or two incoming transactions and runs.
- Pause a beneficiary while its transfer is processing; check the final status and balances.

### Scheduling (R11, R19)

- Credits of 49.99%, exactly 50% and 50.01% of the expected salary: only the last two may trigger an automatic split.
- A credit when no income has been set; a second qualifying credit in the same month; a credit after all rules are paused.
- Payday 29, 30 and 31 against February and 30-day months; the next expected date must fall on the last day of a short month.
- The expected date alone must never trigger a split (FR-08).

### Verification gating (R9, R18)

- For a user at each KYC state (email only, profile done, ID done, approved), call every money-moving endpoint directly: create an active rule, Run Now, simulate a credit, move wallet funds.
- Call KYC steps out of order (liveness first, identity twice, identity after approval) and check the status stays correct.
- Try changing first and last name after approval; the API documents a 409 `NAME_LOCKED`.

### Security and access (R7, R8, R10, R14, R17)

- **Authentication:** password reset without the code step, with another user's verified code, and code reuse; brute force of the 6-digit code (lockout after 5); resend cooldown; password rules; login with an unfinished signup.
- **Sessions:** old tokens after logout and after a password change must be rejected; the remember-me token lasts no more than 30 days; tampered and expired JWTs.
- **Authorization:** two users, A and B. A calls every `{id}` route with B's IDs (read, update, delete, move, transactions). A customer token on every `/admin/*` route; an admin token on customer routes.
- **Input:** script and HTML in names, narrations and sender names, rendered in the web and admin apps; spreadsheet formulas in CSV export fields; oversized and wrong-type uploads; unexpected extra JSON fields such as `balance` or `userId`.
- **Data exposure:** BVN, NIN and account numbers masked in user, admin and notification output; no secrets or stack traces in errors.

## Automation approach and tools

About 80% of automated checks run against the API, because that is where money rules and access controls are enforced, and API tests are fast and stable. A small UI layer covers the journeys a user must be able to complete.

| Need | Tool | Why |
| --- | --- | --- |
| Test runner for API and UI | pytest on Python 3.12, with httpx | Fixtures build a user to any state in one line; parametrize turns boundary tables into tests; pytest-xdist runs workers in parallel; strict expected-failure marks tie known defects to bug IDs |
| Response contract checks | Field-level assertions in each test (the spec documents no response bodies, so schema validation is not possible) | Still catches drift in the fields the tests depend on; the missing schemas are logged as a defect |
| API reference | Spec snapshot saved from `/docs-json` | Kept in the repo at docs/api/openapi.json, so a spec change shows up as a diff |
| Concurrency tests | `ThreadPoolExecutor` firing identical httpx requests | Fires identical requests at the same moment without extra tooling |
| Manual API exploration | Swagger UI and short Python probe scripts | Fast probing while charters are run |
| Mobile checks | Android emulator, manual | Appium setup does not fit a three-day timebox for a smoke-level pass |
| Reporting | pytest-html report; JUnit XML for CI | Readable evidence for each failure, with request and response |
| Continuous integration | GitHub Actions | Runs the suite on every push and on demand |

**Suite layout**

1. `test_money_split.py` — split runs, priority, insufficient funds, rounding, paused rules, reconciliation.
2. `test_duplicates_and_scheduling.py` — repeated and parallel Run Now and wallet moves, the auto-split threshold, a second salary in one month.
3. `test_split_rule_validation.py` — rule values, priorities, names and destinations at their boundaries.
4. `test_access_control.py` and `test_auth_sessions.py` — user-to-user and user-to-admin authorization, tokens, sessions, codes and passwords.
5. `test_kyc_gating.py` — money-moving calls at each KYC state.
6. `test_statements_and_history.py` and `test_notifications.py` — CSV statement reconciliation and formula injection, receipts, paging, dashboard figures, notifications.
7. `test_admin.py` — the admin view of a user's money and PII masking.
8. Web, admin and Android — manual charters with screenshots, not automated.

**Reliability rules**

- Each test creates its own users and data; no test depends on another test's leftovers.
- No fixed waits. Asynchronous outcomes (a beneficiary transfer in `processing`) are polled until a stated timeout.
- Test retries are off, so a flaky test fails visibly and gets fixed instead of hidden. Only rate-limit (429) responses are retried, inside the API client.
- Known product defects are marked as expected failures with the bug ID, so the suite stays green on everything else and turns red if behaviour changes.

## Environments and test data

All testing runs against the hosted dev environment supplied with the brief; there is no separate staging environment.

| Component | Location | Notes |
| --- | --- | --- |
| Backend API | `paysplit-be-dev` (Cloud Run, europe-west1), `/api/v1` | Swagger at `/docs`, spec at `/docs-json` |
| Customer web app | `paysplit-dev-fe` (Cloud Run, europe-west1) | Chrome (latest) primary; one pass on Firefox |
| Admin web app | `paysplit-admin-fe-dev` (Cloud Run, europe-west2) | Supplied admin account |
| Android app | APK from the supplied Drive folder | Android emulator, API level 33 or later |
| Payments | Simulated through `POST /salary-account/simulate-credit` | Beneficiary payouts settle without the real provider |

**Test data**

- **Users:** created fresh per test with unique emails. A small pool of fully verified users is set up once on Day 1 for tests that need KYC approval, because verification cannot be repeated cheaply.
- **Identity:** whichever BVN and NIN test numbers the dev KYC provider accepts (open question).
- **Banks and accounts:** bank codes from `GET /banks`; account numbers that resolve through `POST /beneficiaries/resolve`.
- **Amounts:** all in kobo. Standard set: 60,000,000 (₦600,000), 30,000,000 (₦300,000), odd values that do not divide evenly, 1, 0, negative, and 9,007,199,254,740,993 (just past the safe-integer limit).
- **Clean-up:** test users are tagged by an email prefix so they can be identified; the dev environment is assumed to tolerate leftover data.

## Entry, exit and suspension criteria

The verdict is **Go** only if no Critical or Major defect is open and every P1 risk has been tested; any open Critical defect means **No-go**.

**Entry criteria** (testing starts when)

- [ ] The API health check (`GET /api/v1/health`) responds and the Swagger spec loads.
- [ ] A new user can sign up and receive a verification code.
- [ ] At least one user can reach KYC approval and an active salary account.
- [ ] Simulated credits work for that user.
- [ ] The web app, admin app and APK open and log in.

**Exit criteria** (testing is complete when)

- [ ] Every P1 risk has designed cases executed and its key checks automated.
- [ ] Every P2 risk has at least its main negative paths executed.
- [ ] The automated suite runs from a clean checkout with one command and gives the same result on two consecutive runs.
- [ ] Every defect found is logged with severity, priority and reproduction steps.
- [ ] The test summary records coverage, open defects by severity and the verdict.

**Release verdict rules**

| Verdict | Condition |
| --- | --- |
| Go | No open Critical or Major defects; all P1 risks tested |
| Go with conditions | No open Critical; Major defects have an agreed fix date or workaround |
| No-go | Any open Critical defect, or any P1 risk left untested |

**Suspension and resumption**

Testing of an area is suspended if the environment is down for more than 30 minutes, if signup or KYC is blocked so no funded user can be created, or if a defect stops every test in that area. It resumes once a workaround or fix is in place; the time lost is recorded in the summary.

## Defect management

Severity measures harm to users and their money; priority measures how soon the fix is needed. Each defect gets both.

**Severity**

| Severity | Definition | PaySplit example |
| --- | --- | --- |
| S1 Critical | Money lost, created or sent to the wrong party; account takeover; another user's data exposed; a verification control bypassed | Two parallel Run Now calls both allocate the same salary |
| S2 Major | A core flow fails or shows wrong money or status information, with no workaround | A rule that should be skipped is partly paid |
| S3 Minor | A flow works but with wrong validation, messages or display; a workaround exists | Priority 0 is accepted but behaves as priority 1 |
| S4 Trivial | Cosmetic or wording issue with no effect on outcomes | Misaligned label on the wallet form |

**Priority**

| Priority | Meaning |
| --- | --- |
| P1 | Fix before release; blocks the Go verdict |
| P2 | Fix in the current release cycle |
| P3 | Fix when convenient |

Severity and priority usually match, but not always: a cosmetic error on the salary account number shown to employers is S4 but P1.

**Bug report contents**

1. ID (`PS-BUG-001` onward) and a one-line title that states the fault.
2. Severity, priority, component (API, web, admin, Android) and linked risk ID.
3. Environment, build or date, and test user used.
4. Preconditions, then numbered steps, including the exact request and response for API defects.
5. Expected result, citing the PRD requirement (for example FR-19).
6. Actual result, with evidence: response body, screenshot or pytest-html report.
7. Reproduction rate (for example 5 of 5 runs) and any workaround.

Defects are logged as issues in the test repository and linked from the test summary. Each one is re-checked before the summary is written.

## Schedule and deliverables

*Diagram: P1 money risks are tested first, on Day 1 (three-day plan · 3 days, 3 gates)*

Each day ends with a gate. Work moves on only when the gate passes, and any P1 work that slips is carried forward ahead of P2 work.

**Deliverables**

| Deliverable | Form | Ready by |
| --- | --- | --- |
| Test strategy | This document | Day 1 |
| Test-case set | Spreadsheet of cases, each linked to a risk ID and PRD requirement | Day 2, updated Day 3 |
| Automated test repository | pytest project with a README and one-command run | Started Day 1, final Day 3 |
| Bug reports | Issues in the test repository, format as in Defect management | Logged as found |
| Test summary report | Coverage by risk, defects by severity, go / no-go verdict | Day 3 |
| Tool-choice writeup | Tools used and why, expanded from Automation approach | Day 3 |

## Assumptions, constraints and open questions

The largest constraint is that provider failures cannot be injected, so transfer retry and timeout behaviour (FR-28) can only be partly tested.

**Constraints**

- Three days, one tester, black-box access only: no source code, database or logs.
- No control over the payment or KYC providers, so timeouts, duplicate provider events and reversals cannot be forced.
- One shared dev environment; other candidates' activity may affect timing and shared data such as the admin overview totals.

**Assumptions**

- The simulated credit runs the same split logic as a real salary payment, as its API description states.
- The dev environment allows enough new accounts for per-test users. If rate limits block this, that is recorded as a finding and the verified-user pool is reused.
- The separate Project Scope document adds no requirements that conflict with the PRD; it will be reviewed on Day 1.

**Open questions**

| # | Question | Affects |
| --- | --- | --- |
| Q1 | How can automated tests read email verification codes: a test inbox, a fixed dev code, or a back-door endpoint? | Per-test users (R14 and all API suites) |
| Q2 | Which BVN, NIN and selfie inputs pass KYC in the dev environment? | Verified-user pool (R9, R18) |
| Q3 | Should percentage rules use the credited salary (PRD) or the current balance (API description)? | R3 |
| Q4 | Is the priority range 1–10 (PRD) or 1–100 (API)? | R4 |
| Q5 | Is the admin-initiated test pay-in (FR-32) expected in this build, or is the user-side simulated credit its replacement? | R20 |
| Q6 | Is "a credit of at least 50% of expected salary" the agreed rule for identifying salary? | R11 |
| Q7 | Which transaction limits and fees apply? None are documented in the API. | R9 |
| Q8 | Are PDF statements and receipt downloads expected in this build? | R20 |

Until answered, each question is tested against the PRD wording and the outcome is reported, not assumed.
