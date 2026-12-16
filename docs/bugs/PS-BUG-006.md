# PS-BUG-006 — Impossible dates in history filters roll over instead of being rejected

| Field | Value |
| --- | --- |
| Severity | S3 Minor — a statement can silently cover the wrong period |
| Priority | P2 |
| Component | API: `GET /api/v1/transactions` and `GET /api/v1/transactions/export` (`from`, `to`) |
| Risk | R15 (statements disagree with the user's intent), R17 (input validation) |
| Requirement | FR-22 "filter transaction history by date"; spec: "From date (inclusive), YYYY-MM-DD, Lagos time" |
| Environment | Dev API, 2026-12-12 |
| Reproduction | 9 of 9 dates tried (deterministic) |
| Automated test | `tests/api/test_statements_and_history.py::test_csv_rejects_bad_filters` (month-13, november-42, february-30) |

## Steps
A user whose only transactions are dated 2026-12-12:
1. `GET /transactions/export?to=2026-11-42`
2. `GET /transactions/export?to=2026-13-45`
3. `GET /transactions/export?from=2026-02-30`

## Expected
400, as for a badly formatted date (`from must be YYYY-MM-DD`): these dates do not exist.

## Actual
200 with rows. The dates are rolled over to real ones:
- `to=2026-11-42` is read as 12 December, so a statement "to the end of November" **includes December transactions**;
- `to=2026-13-45` and `to=9999-99-99` return everything; `from=2026-12-32` and `from=2026-13-45` return nothing;
- `from=2026-02-30` and `from=2026-00-10` are accepted.
The list and the CSV export behave the same.

## Impact
A typo in a date (or a client that builds "last day of month" as day 31 for every month) silently
returns a statement for a different period, with no error. Statements are used for reconciliation.

## Notes
Validation checks the `YYYY-MM-DD` shape only. Parsing with a strict calendar check (for example
`isValid(parse(...))` and comparing the round-tripped string) would reject them.
