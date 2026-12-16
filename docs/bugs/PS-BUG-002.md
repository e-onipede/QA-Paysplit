# PS-BUG-002 — Draft (paused) split rules cannot be saved before KYC approval

| Field | Value |
| --- | --- |
| Severity | S3 Minor — onboarding is less flexible than specified; no money risk |
| Priority | P2 |
| Component | API: `POST /api/v1/split-rules` |
| Risk | R9 (verification gating), inverse case |
| Requirement | FR-06 "users may ... create or edit draft split rules" before KYC approval; FR-02 |
| Environment | Dev API, 2026-12-11 |
| Reproduction | 3 of 3 (users at email-only, profile-done and identity-passed stages) |
| Automated test | `tests/api/test_kyc_gating.py::test_draft_rule_can_be_saved_before_kyc` |

## Steps
1. Register a user (email verified, KYC not approved). Create a wallet: succeeds (201).
2. `POST /split-rules` with `"status": "paused"` and that wallet as destination.

## Expected
The rule is saved as a draft/paused rule that will not execute until KYC is approved (FR-06).

## Actual
`403 KYC_REQUIRED` "Complete identity verification (KYC) to use this feature." Wallets can be
configured before KYC but rules cannot, so the setup checklist cannot be completed in the order the PRD describes.

## Notes
The API has no Draft status (only active / paused), which is itself a gap against FR-17.
Blocking *active* rules before KYC is correct and is covered by a passing test.
