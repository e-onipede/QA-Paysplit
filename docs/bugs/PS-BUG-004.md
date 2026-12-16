# PS-BUG-004 — Contradictory split-rule destination is accepted silently

| Field | Value |
| --- | --- |
| Severity | S3 Minor — input validation gap; the stored rule is a valid wallet rule |
| Priority | P3 |
| Component | API: `POST /api/v1/split-rules` |
| Risk | R4 (invalid rules accepted), R17 (input validation) |
| Requirement | FR-14 "Each rule has exactly one destination"; "The form validates required fields and invalid allocation values" |
| Environment | Dev API, 2026-12-11 |
| Reproduction | 1 of 1 |
| Automated test | `tests/api/test_split_rule_validation.py::test_malformed_destination_is_rejected[both_ids]` |

## Steps
`POST /split-rules` with `destinationType: "wallet"`, a valid own `walletId`, **and** a random
`beneficiaryId` (UUID that does not exist).

## Expected
422: a rule must have exactly one destination; the extra, non-existent beneficiary should be refused.

## Actual
201 Created. The beneficiaryId is ignored and the rule is stored against the wallet.

## Notes
Low impact today, but ambiguous money instructions should be refused rather than reinterpreted;
a client bug sending both IDs would get no warning about which destination will be paid.
