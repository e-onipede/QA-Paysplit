# PS-BUG-001 — Run Now splits an already-split salary a second time

| Field | Value |
| --- | --- |
| Severity | S1 Critical — the same salary is paid out twice to destinations |
| Priority | P1 — blocks release |
| Component | API: `POST /api/v1/split-runs` (Run Now) |
| Risk | R1 (duplicate split), R3 (percentage base) |
| Requirement | FR-18 "Manual execution must not cause the same salary payment to be split again"; FR-28; PRD 9.4 |
| Environment | Dev API `paysplit-be-dev` (europe-west1), 2026-12-11 |
| Reproduction | 3 of 3 runs (manual recon + 2 automated runs) |
| Automated test | `tests/api/test_duplicates_and_scheduling.py::test_run_now_does_not_resplit_a_salary_already_split` |

## Preconditions
KYC-approved user with an active salary account, expected monthly salary N600,000 (`PUT /setup/income`).

## Steps
1. Create four wallets and four active rules, priorities 1–4: 10%, N100,000 ("Mum"), N50,000 ("Brother"), N200,000 ("Save").
2. `POST /salary-account/simulate-credit` `{"amount": 60000000}` (N600,000).
   The response shows `autoSplit: true`, run `status: completed`, `toWallets: 41000000`. Salary balance is N190,000. Correct.
3. Immediately call `POST /split-runs` (Run Now) with no body.

## Expected
Run Now finds no unallocated salary funds for this salary payment (all rules already executed for it)
and allocates nothing, or explains there is nothing to split. Mum's wallet stays at N100,000.

## Actual
A new run (`trigger: manual`, `status: partial`, `baseAmount: 19000000`) re-applies every rule to the N190,000 remainder:

| Rule | Allocated in auto run | Allocated again by Run Now |
| --- | --- | --- |
| 10% | N60,000 | N19,000 (10% of the remainder, not of the salary) |
| Mum, N100,000 | N100,000 | **N100,000** |
| Brother, N50,000 | N50,000 | **N50,000** |
| Save, N200,000 | N200,000 | skipped (insufficient funds) |

Mum's wallet ends at N200,000 from one N100,000 rule and one salary. With beneficiary destinations,
these would be two real external payments.

Evidence (recon run): auto run `7b57a503-f5dc-4ecb-8065-2e4ffd05cd38`, manual run
`43fdf55e-1dc5-4046-8746-1caa8a4235c5`, credit `PAY-20261211-5VDE45`.

## Notes
- The manual run uses the *current balance* as the percentage base, contradicting FR-15
  (base = original confirmed salary). The API description says this is intended ("Percentage rules
  apply to the current balance"), so the spec itself conflicts with the PRD.
- Likely cause: Run Now does not track which salary credits have already been split; it treats any
  balance as fresh funds.
