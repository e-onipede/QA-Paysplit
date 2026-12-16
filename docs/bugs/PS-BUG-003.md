# PS-BUG-003 — A second salary credit in the same pay cycle triggers a second automatic split

| Field | Value |
| --- | --- |
| Severity | S2 Major — fixed-amount rules are paid twice in one month |
| Priority | P1 — needs a product decision before release (see Q6) |
| Component | API: automatic split on `POST /salary-account/simulate-credit` (real credit flow) |
| Risk | R11 (automatic split runs twice in a pay cycle) |
| Requirement | FR-18 "The same salary payment or pay cycle cannot trigger duplicate split execution"; FR-28 "The same pay-cycle execution cannot be processed twice" |
| Environment | Dev API, 2026-12-11 |
| Reproduction | 1 of 1 automated run |
| Automated test | `tests/api/test_duplicates_and_scheduling.py::test_second_salary_in_same_month_does_not_auto_split_twice` |

## Preconditions
KYC-approved user, expected monthly salary N600,000, payday 28. One active rule: N100,000 to a wallet.

## Steps
1. `POST /salary-account/simulate-credit` `{"amount": 60000000}` — response `autoSplit: true`.
2. Repeat the same call in the same month.

## Expected
The pay cycle has already been split, so the second credit is not split automatically
(it stays in the salary account; the user may choose what to do with it).

## Actual
The second response also has `autoSplit: true`; the rule pays N100,000 again in the same pay cycle.

## Notes
- The trigger rule appears to be purely "credit >= 50% of expected salary", with no per-cycle check.
- Severity depends on open question Q6 (how PaySplit identifies salary). If two credits in a month
  are legitimately two salaries, the PRD still requires one automatic split per pay cycle.
