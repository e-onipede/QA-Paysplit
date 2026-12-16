# PaySplit QA — tool-choice writeup

Testing PaySplit means proving that money is never created, lost, duplicated or shown to the wrong person.
Every tool below was chosen for that goal, under three constraints: a 3-day timebox, free tools only, and a
shared hosted dev environment that I do not control.

## Choices

| Need | Tool | Why this one | Considered and rejected |
| --- | --- | --- | --- |
| Language and test runner | **Python 3.12 + pytest** | Fixtures build a user to any state in one line; `parametrize` turns boundary tables (11 invalid rule values, 3 auto-split thresholds) into separate, named tests; mature plugins for parallelism and reporting. | Playwright Test + TypeScript (in the first draft of the strategy): strong for UI, but 80% of the risk sits in the API, and one language for tests, probes and report builders is faster in a 3-day box. Postman/Newman: hard to express the money oracle and concurrency checks. |
| HTTP client | **httpx** | Sync API, timeouts, multipart upload (liveness selfie), easy to share across threads for race tests. Wrapped in a thin client that never raises, so tests assert on raw status codes and bodies. | `requests`: equivalent, but httpx has stricter timeouts by default. |
| Parallel runs | **pytest-xdist** (`-n 2 --dist loadfile`) | Halves wall time; `loadfile` keeps module-scoped users on one worker. Two workers is the measured ceiling before the disposable inbox rate-limits us. | More workers: tried, caused 429s on inbox creation. |
| Race / idempotency tests | **`concurrent.futures.ThreadPoolExecutor`** | Fires 5 identical Run Now or wallet-move requests at the same moment with no extra tooling. | k6 / Locust: built for load, not for asserting exact money outcomes; load on a shared dev environment would also hurt other candidates. |
| Email verification codes | **mail.tm disposable inboxes** (public API) | Signup codes are only emailed. mail.tm needs no account or key, so every test gets a fresh, real address and reads its own code. Back-off on 429. | Mailtrap / Gmail API: need an account and credentials; a shared inbox would mix codes between parallel tests. |
| KYC | **Dev provider's sandbox BVN `22222222222`** + a generated selfie (**Pillow**) | Real KYC path end to end; the selfie is generated in code, so no personal image is stored in the repo. | Mocking KYC: would skip the gating logic under test. |
| Money in | **`POST /salary-account/simulate-credit`** (dev hook) | The documented QA hook; it goes through the real credit flow (notification, auto-split). | None available; real pay-ins are not possible in dev. |
| Money oracle | **Own code: `paysplit/ledger.py`** | Checks independently of what the app reports: credits = salary + wallets (+ payouts), integer kobo, no negatives. Every money test ends with it. | Trusting the app's own totals: that is what is under test. |
| Known defects | **Strict xfail, `@bug("PS-BUG-00x")`** | The suite stays green on everything else and turns red the moment a defect is fixed or changes, so the bug list cannot go stale. | Skipping failing tests: hides regressions. |
| Contract checks | **Field-level assertions** + a spec snapshot in the repo | The published OpenAPI documents no response bodies (PS-BUG-005), so schema validation is impossible. | jsonschema/openapi-core: installed, then removed once the gap was found. |
| Reports | **pytest-html** (self-contained) + **JUnit XML** | HTML for people, with the request/response in each failure; XML for CI and for generating the test-case workbook. | Allure: nicer, but needs a Java CLI to view. |
| Secrets | **python-dotenv**, `.env` git-ignored, `.env.example` committed | Admin credentials from the brief never enter the repo. | — |
| Exploration | **Swagger UI** (`/docs`) and short Python probe scripts | Fast probing before writing tests; every finding that matters was turned into an automated test, so each bug report can be re-run from the suite. | Ad hoc Postman collections: not versioned with the tests. |
| Front-end checks | **Static scan of the Next.js bundles** (Python) + **manual browser pass** in Chrome | The scan finds raw-HTML sinks, client-side secrets and token storage without logging in; the manual pass confirms rendering of planted payloads. | Full Playwright UI suite: low return for the timebox given the API-first risk profile. |
| Mobile | **Manual smoke on an Android emulator** | A smoke-level pass fits the timebox. | Appium: setup cost does not fit 3 days. |
| Test cases | **Excel workbook built by script** (**openpyxl**; formulas checked with **pycel**) | One row per automated test, generated from the catalogue and the latest JUnit results, so documentation and code cannot drift. Summary counts are live formulas. | Hand-maintained spreadsheet: goes stale after the first re-run. |
| Strategy | **Shared doc**, exported to `docs/Test_Strategy.md` | Reviewers can comment in place; the repo copy travels with the submission. | — |

## Trade-offs I accepted

- **Real users per test are slow.** Each approved user needs an inbox, an emailed code, KYC and an account
  number. It makes every test independent and realistic, at the cost of wall time and exposure to network
  faults (two local outages hit overnight runs; affected tests were re-run, and the reports say so).
- **No beneficiary payouts.** No bank/account resolves in dev (open question Q9), so money tests use wallets.
  Transfer failure and retry paths remain untested and are listed as a residual risk.
- **Login throttling test is opt-in.** The limit is per IP, so running it would throttle every other login on
  the machine for a minute.

## Run it

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env    # add the admin credentials from the brief
.venv\Scripts\python -m pytest -n 2 --dist loadfile --html=reports/report.html --self-contained-html
```
