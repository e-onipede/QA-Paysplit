"""Settings come from environment variables or a local .env file (never committed)."""
from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    api_url: str = os.getenv(
        "PAYSPLIT_API_URL",
        "https://paysplit-be-dev-14573850302.europe-west1.run.app/api/v1")
    admin_email: str = os.getenv("PAYSPLIT_ADMIN_EMAIL", "")
    admin_password: str = os.getenv("PAYSPLIT_ADMIN_PASSWORD", "")
    user_password: str = os.getenv("PAYSPLIT_TEST_PASSWORD", "Qa!Test12345")
    # KYC test identity accepted by the dev environment (sandbox BVN, see README)
    test_bvn: str = os.getenv("PAYSPLIT_TEST_BVN", "")
    test_nin: str = os.getenv("PAYSPLIT_TEST_NIN", "")


settings = Settings()
