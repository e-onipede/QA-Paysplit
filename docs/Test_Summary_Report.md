# PaySplit — Test Summary Report

Reference build: hosted dev environment (API `paysplit-be-dev`, web `paysplit-dev-fe`, admin `paysplit-admin-fe-dev`) ·
Test basis: PRD v1.2, Project Scope v0.1, OpenAPI spec at `/docs-json` · Strategy: [Test_Strategy.md](Test_Strategy.md)

## 1. Verdict: No-go

PaySplit is **not ready to move real salaries**. Most of the product behaves correctly, but the core
promise, that each salary is split once, does not hold. The strategy's release rule is "any open Critical defect means No-go".
One Critical defect is open.

- **PS-BUG-001 (S1 Critical, P1).** Pressing Run Now after the automatic split splits the same salary again.
  In testing, a ₦100,000 rule for "Mum" paid ₦200,000 from one salary. With beneficiary destinations,
  these would be two real bank transfers.
- **PS-BUG-003 (S2 Major, P1).** A second qualifying credit in the same pay cycle triggers a second automatic split,
  so every fixed-amount rule pays twice that month. FR-18 and FR-28 both forbid this.
- **Transfers to beneficiaries could not be tested.** No bank account resolves in the dev environment, so
  payouts, transfer failures and retries are unverified. Every money test used wallets instead.

**What would change the verdict.** Fixing PS-BUG-001, and either fixing PS-BUG-003 or agreeing a product rule for it (open question Q6),
would move the verdict to **Go with conditions**. That verdict would also need a passing beneficiary payout test once a
resolvable test account exists, and the P1 web and admin UI charters to be run.

## 2. Results at a glance

| Measure | Result |
| --- | --- |
| Test cases designed | 96 (83 automated, 13 manual charters) |
| Automated test items executed | 155 (parametrised cases count once per variant) |
| Passed | **144** |
| Failed as expected on a logged defect (strict xfail) | **10**, covering 6 defects |
| Skipped | 1: the login-throttle test, which is opt-in because it throttles every login from the machine for a minute |
| Unexplained failures | **0** |
| Manual charters run | 0 of 13 (web, admin, Android, beneficiary payouts) |
| Defects logged | 6: 1 Critical, 1 Major, 3 Minor, 1 Trivial |

Results come from full regression run 1. Thirteen tests in that run were hit by local network faults (DNS
failures and one dropped connection), not by the product. All thirteen passed when re-run. The
[test-case workbook](PaySplit_Test_Cases.xlsx) records the result of every case.

**Results by area (automated)**

| Area | Cases | Items | Pass | Expected fail (bug) | Skipped |
| --- | --- | --- | --- | --- | --- |
| Money split | 8 | 10 | 8 | 0 | 0 |
| Duplicates & scheduling | 8 | 15 | 6 | 2 (PS-BUG-001, 003) | 0 |
| Rule validation | 9 | 30 | 8 | 1 (PS-BUG-004) | 0 |
| Access control | 8 | 24 | 8 | 0 | 0 |
| Auth & sessions | 9 | 13 | 8 | 0 | 1 |
| KYC gating | 5 | 9 | 4 | 1 (PS-BUG-002) | 0 |
| Admin | 5 | 5 | 5 | 0 | 0 |
| Statements & history | 22 | 40 | 21 | 1 (PS-BUG-006) | 0 |
| Notifications | 6 | 6 | 6 | 0 | 0 |
| API contract | 3 | 3 | 2 | 1 (PS-BUG-005) | 0 |

*Counts are test cases. A case with variants passes only when all its variants pass. The 10 expected-fail items
come from 7 cases.*

## 3. Defects

| ID | Title | Severity | Priority | Requirement |
| --- | --- | --- | --- | --- |
| [PS-BUG-001](bugs/PS-BUG-001.md) | Run Now splits an already-split salary a second time | S1 Critical | P1 | FR-18, FR-28 |
| [PS-BUG-003](bugs/PS-BUG-003.md) | A second salary credit in the same pay cycle triggers a second automatic split | S2 Major | P1 | FR-18, FR-28 |
| [PS-BUG-002](bugs/PS-BUG-002.md) | Draft (paused) split rules cannot be saved before KYC approval | S3 Minor | P2 | FR-06 |
| [PS-BUG-006](bugs/PS-BUG-006.md) | Impossible dates in history filters roll over instead of being rejected | S3 Minor | P2 | FR-22 |
| [PS-BUG-004](bugs/PS-BUG-004.md) | Contradictory split-rule destination is accepted silently | S3 Minor | P3 | FR-14 |
| [PS-BUG-005](bugs/PS-BUG-005.md) | OpenAPI spec documents no response bodies | S4 Trivial (S3 for the project) | P3 | Scope §6, §8 |

Each defect is reproduced by an automated test marked with its bug ID. The test is a strict expected failure, so the suite
turns red as soon as a fix lands and the bug list cannot go stale.

## 4. Coverage by risk

Risk IDs and priorities are from the [test strategy](Test_Strategy.md#risk-assessment).

| Risk | Priority | What was tested | Outcome |
| --- | --- | --- | --- |
| R1 Same funds split twice | P1 | Run Now after an auto split; 5 parallel Run Now calls | **Fails: PS-BUG-001.** Parallel calls are safe: funds moved once. |
| R2 Allocations do not reconcile | P1 | PRD scenario A to the kobo; independent ledger check after every money test; mass assignment of balances | Holds |
| R3 Wrong percentage base | P1 | Percentage taken from the original salary on the automatic split | Holds for the auto split. Run Now uses the current balance (part of PS-BUG-001). |
| R4 Invalid rules accepted | P1 | 11 invalid values, value and priority boundaries, salary cap, PATCH validation | Holds, apart from PS-BUG-004 (both destination IDs accepted) |
| R5 Partial payment / overdraft | P1 | Scenario B: an unaffordable rule is skipped, not part-paid; lower priorities still run; rounding on 3 odd amounts | Holds |
| R6 Wallet move overdraws or repeats | P1 | 5 parallel moves; move above balance; 0, negative and fractional amounts | Holds |
| R7 Password-reset takeover | P1 | Reset without the emailed code | Holds (rejected) |
| R8 Cross-user access | P1 | User A against user B on 10 routes; rule targeting B's wallet; receipts, CSV, notifications | Holds. Beneficiary routes not covered (blocked). |
| R9 Unverified user moves money | P1 | Active rule, credit, Run Now and wallet move at 3 KYC stages | Holds. The inverse (draft rules before KYC) fails: PS-BUG-002. |
| R10 Customer reaches admin / admin leaks PII | P1 | Customer token on admin routes; forged and `alg:none` JWTs; admin masking; admin token cannot simulate a customer credit | Holds |
| R11 Auto split twice or never | P1 | Trigger threshold at 49.99%, 50% and 50.01% of salary; second credit in the same month | Threshold holds. **Second credit fails: PS-BUG-003.** |
| R12 Failed or stuck transfer | P2 | — | **Not tested.** No beneficiary account resolves in dev (Q9). |
| R13 Two rules for one destination | P2 | By create and by PATCH; deleting a wallet removes its rule | Holds |
| R14 Sessions and codes | P2 | Logout and password change revoke tokens; code lockout after 5 tries; password rules; no account enumeration | Holds. Login throttling is per IP, not per account (observation). |
| R15 Views disagree; CSV injection | P2 | CSV equals history to the kobo; formulas neutralised in every text column; dashboard, cash flow and admin match the ledger | Holds |
| R16 Deletes lose money or history | P2 | A wallet that holds money cannot be deleted | Holds for wallets. Rule and beneficiary deletes not tested. |
| R17 Script and bad input | P2 | API input validation; date filters; static scan of web and admin bundles | API holds, apart from PS-BUG-006. Rendering in the UI not yet confirmed (manual charter not run). |
| R18 KYC out of order | P2 | Liveness before identity; names locked after approval | Holds |
| R19 Payday in short months | P3 | Lagos-time date ranges only | Payday 29–31 not tested |
| R20 Missing features | P3 | Receipts exist and match history. There is no Draft rule status (PS-BUG-002). | PDF statements and admin pay-in not assessed |

## 5. What works well

- **Money is conserved.** In every passing money test, credits equalled the salary balance plus the wallet balances, to the kobo,
  with no negative balances and no fractional kobo. This was checked by an independent oracle, not by the app's own totals.
- **Concurrency is handled.** Five simultaneous Run Now calls, or five simultaneous wallet moves, moved money once and never overdrew.
- **Access control is solid.** No route let one user read or change another user's data. Customers could not reach admin routes,
  and forged tokens were rejected.
- **Verification gating holds at the API.** Unverified users cannot activate rules, receive credits, run splits or move money.
- **Statements are trustworthy.** CSV exports reconcile with history and balances, and spreadsheet formulas are neutralised.
- **Authentication basics are sound.** Tokens are revoked on logout and on password change, codes lock out, and
  password reset needs the emailed code.

## 6. Not tested and residual risk

| Gap | Why | Residual risk |
| --- | --- | --- |
| Beneficiary payouts, transfer failures and retries (FR-12, FR-13, FR-28) | No bank/account combination resolves in dev (14 tried, Q9); provider failures cannot be injected | **High.** PS-BUG-001 and PS-BUG-003 would become real double payments to external accounts. |
| Web and admin UI charters (10 cases, 8 of them P1) | Time; API-first plan | Medium. The API enforces the rules, but stored-XSS rendering, the UI rule builder and the UI Run Now path are unconfirmed. Probes are planted on a test user, ready for the pass. |
| Android app (2 charters) | Time | Low to medium: smoke level only was planned |
| Payday on days 29–31 in short months (R19) | Time | Low |
| Accessibility (WCAG 2.2 AA) | Out of scope for a formal audit | Unknown |
| Login throttling | Opt-in test; manual probe only | Low: 10 attempts per 60 s per IP was observed, with recovery |

## 7. Exit criteria

| Exit criterion (from the strategy) | Status |
| --- | --- |
| Every P1 risk has designed cases executed and its key checks automated | Met for R1–R11 at the API, with wallet destinations only |
| Every P2 risk has at least its main negative paths executed | Not met: R12 is blocked; R16 is partial |
| The suite runs from a clean checkout with one command, with the same result on two consecutive runs | Partly met. One-command run works; one full run is recorded and a second consecutive full run is outstanding. |
| Every defect is logged with severity, priority and reproduction steps | Met: 6 reports, each with an automated reproduction |
| The test summary records coverage, open defects by severity and the verdict | Met (this report) |

## 8. Recommendations

1. **Fix PS-BUG-001 before anything else.** Run Now should split only salary credits that have not yet been split, and should
   use the original salary as the percentage base (FR-15). Add an idempotency key, or a per-credit "split" marker, to every
   money-moving endpoint.
2. **Decide Q6, then fix PS-BUG-003.** Allow one automatic split per pay cycle. Leave extra credits in the salary account for the user to act on.
3. **Provide a resolvable test bank account** and a way to force transfer failures in dev, so that FR-28 retry and failure behaviour can be tested.
4. **Fix PS-BUG-006** before statements are used for reconciliation, and add a Draft status to rules (PS-BUG-002, FR-06, FR-17).
5. **Publish response schemas** in the OpenAPI spec (PS-BUG-005), so that clients and tests can validate against the contract.
6. Re-run the full suite after the fixes. The strict expected-failure marks show at once which defects are closed.

## 9. Open questions

| # | Question | Status |
| --- | --- | --- |
| Q1 | How can tests read email codes? | Answered: disposable mail.tm inboxes |
| Q2 | Which KYC inputs pass in dev? | Answered: sandbox BVN `22222222222`; any JPG passes liveness in dev |
| Q3 | Percentage base: credited salary or current balance? | The PRD says salary. The auto split complies; Run Now does not (PS-BUG-001). |
| Q4 | Priority range 1–10 (PRD) or 1–100 (API)? | The API accepts 1–100 and rejects values outside it. This differs from the PRD and needs confirmation. |
| Q6 | Is "credit ≥ 50% of expected salary" the salary rule? | Open. It decides the severity of PS-BUG-003. |
| Q9 | Which bank/account resolves in dev? | Open. It blocks all beneficiary testing. |

## 10. Test execution notes

- **Environment:** a shared hosted dev environment. Admin-wide totals can move because of other testers, so tests assert per-user figures only.
- **Infrastructure faults, not product faults:**
  - mail.tm rate-limited inbox creation above two parallel workers.
  - Two local internet outages broke overnight runs.
  - All affected tests were re-run, and none were counted as product results.
- **Run cost:** a full run creates about 60 real users (signup, email code, KYC, salary account) and takes 10–15 minutes on a stable connection.
