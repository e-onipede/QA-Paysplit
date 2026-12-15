"""The published OpenAPI contract (Project Scope §6, §8: the spec is the single source of truth)."""
import httpx
import pytest

from paysplit.config import settings
from paysplit.markers import bug

pytestmark = pytest.mark.p2


@pytest.fixture(scope="module")
def spec():
    base = settings.api_url.rsplit("/api/", 1)[0]
    r = httpx.get(f"{base}/docs-json", timeout=60)
    assert r.status_code == 200, r.text[:200]
    return r.json()


def operations(spec):
    for path, ops in spec["paths"].items():
        for method, op in ops.items():
            yield method.upper(), path, op


def test_spec_is_openapi_3_and_lists_the_money_endpoints(spec):
    assert spec["openapi"].startswith("3.")
    paths = spec["paths"]
    for p in ("/api/v1/split-rules", "/api/v1/split-runs", "/api/v1/transactions/export", "/api/v1/wallets/{id}/move"):
        assert p in paths, f"{p} missing from the contract"


def test_every_operation_except_public_ones_requires_bearer_auth(spec):
    public = {"/", "/api/v1/health", "/api/v1/banks", "/api/v1/kyc/countries", "/api/v1/categories",
              "/api/v1/wallets/accent-colors"}
    open_ops = [f"{m} {p}" for m, p, op in operations(spec)
                if not op.get("security") and not p.startswith("/api/v1/auth/") and p not in public
                and p != "/api/v1/admin/auth/login"]
    assert not open_ops, f"Operations the contract marks as needing no token: {open_ops}"


@bug("PS-BUG-005", "The spec publishes no response schemas")
def test_every_success_response_documents_its_body(spec):
    missing = [f"{m} {p}" for m, p, op in operations(spec)
               if any(code.startswith("2") and not r.get("content") for code, r in op.get("responses", {}).items())]
    assert not missing, f"{len(missing)} operations have no documented response body, e.g. {missing[:5]}"
