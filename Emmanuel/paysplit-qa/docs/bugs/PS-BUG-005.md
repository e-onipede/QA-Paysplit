# PS-BUG-005 — OpenAPI spec documents no response bodies

| Field | Value |
| --- | --- |
| Severity | S4 Trivial for users; S3 for the project — the contract other roles build against is incomplete |
| Priority | P3 |
| Component | API documentation: `GET /docs-json` |
| Risk | Integration drift between backend, web, mobile and test suites |
| Requirement | Project Scope §8 "the OpenAPI contract is … the single source of truth for the API"; §6 "the API documented (OpenAPI)" |
| Environment | Dev API, 2026-12-12 |
| Reproduction | 1 of 1 (deterministic) |
| Automated test | `tests/api/test_api_contract.py::test_every_success_response_documents_its_body` |

## Steps
1. `GET https://paysplit-be-dev-14573850302.europe-west1.run.app/docs-json`.
2. For each operation, look at its `2xx` response.

## Expected
Each success response has a `content` schema (for example `application/json` → `$ref` to a response DTO),
so clients and tests can validate fields and types against the contract.

## Actual
0 of 70 success responses have a schema. Only the 27 request DTOs are published. Field names such as
`signedAmount`, `splitRun.skipped[]` or `pagination.pages` exist only in the running service and in the
operation descriptions' prose.

## Impact
- Frontend and mobile builds cannot generate typed clients for responses; drift is found at run time.
- The test suite cannot do schema-level contract checks, so it asserts individual fields instead
  (see the strategy's automation table).

## Notes
In NestJS this usually means `@ApiOkResponse({ type: ... })` / `@ApiResponse` decorators are missing
on the controllers.
