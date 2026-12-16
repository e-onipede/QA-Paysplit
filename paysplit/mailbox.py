"""Disposable inboxes (mail.tm) so tests can read PaySplit's emailed 6-digit codes.

PaySplit only delivers verification and reset codes by email, so every test that
creates a user needs a real inbox it can read programmatically.
"""
from __future__ import annotations

import random
import re
import secrets
import time
from dataclasses import dataclass, field

import httpx

MAILTM = "https://api.mail.tm"
CODE_RE = re.compile(r"\b(\d{6})\b")


def _call(c: httpx.Client, method: str, url: str, attempts: int = 8, **kw) -> httpx.Response:
    """mail.tm rate-limits by IP (429). Back off and retry so test setup is not flaky."""
    delay = 2.0
    for _ in range(attempts):
        r = c.request(method, url, **kw)
        if r.status_code != 429:
            r.raise_for_status()
            return r
        wait = float(r.headers.get("retry-after") or delay)
        time.sleep(wait + random.uniform(0, 1))
        delay = min(delay * 2, 30)
    r.raise_for_status()
    return r


@dataclass
class Mailbox:
    address: str
    password: str
    token: str
    seen: set[str] = field(default_factory=set)

    @classmethod
    def create(cls, prefix: str = "psqa") -> "Mailbox":
        with httpx.Client(base_url=MAILTM, timeout=20) as c:
            domain = _call(c, "GET", "/domains").json()["hydra:member"][0]["domain"]
            address = f"{prefix}{secrets.token_hex(5)}@{domain}"
            password = secrets.token_urlsafe(16)
            _call(c, "POST", "/accounts", json={"address": address, "password": password})
            token = _call(c, "POST", "/token", json={"address": address, "password": password}).json()["token"]
        return cls(address, password, token)

    def _client(self) -> httpx.Client:
        return httpx.Client(base_url=MAILTM, timeout=20,
                            headers={"Authorization": f"Bearer {self.token}"})

    def wait_for_code(self, timeout: float = 90, poll: float = 3) -> str:
        """Return the 6-digit code from the newest unseen email, waiting up to `timeout` s."""
        deadline = time.monotonic() + timeout
        with self._client() as c:
            while time.monotonic() < deadline:
                r = _call(c, "GET", "/messages")
                for m in r.json().get("hydra:member", []):
                    if m["id"] in self.seen:
                        continue
                    self.seen.add(m["id"])
                    full = _call(c, "GET", f"/messages/{m['id']}").json()
                    text = " ".join([full.get("subject") or "", full.get("text") or "",
                                     " ".join(full.get("html") or [])])
                    match = CODE_RE.search(text)
                    if match:
                        return match.group(1)
                time.sleep(poll)
        raise TimeoutError(f"No code email reached {self.address} within {timeout}s")
