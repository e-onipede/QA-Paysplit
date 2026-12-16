"""Thin HTTP client for the PaySplit API. Tests assert on raw responses, so it never raises."""
from __future__ import annotations

import time

import httpx

from .config import settings


class Api:
    def __init__(self, token: str | None = None, base_url: str | None = None):
        self.token = token
        self.http = httpx.Client(base_url=base_url or settings.api_url, timeout=60)

    def _headers(self, token: str | None) -> dict:
        t = token if token is not None else self.token
        return {"Authorization": f"Bearer {t}"} if t else {}

    def request(self, method: str, path: str, *, token: str | None = None, retry_429: bool = True,
                **kw) -> httpx.Response:
        """Retries PaySplit's rate limiter (429) with back-off so shared-environment throttling
        does not show up as false failures. Pass retry_429=False when testing rate limits."""
        headers = {**self._headers(token), **kw.pop("headers", {})}
        delay = 2.0
        for _ in range(6):
            files = kw.get("files")
            if files:  # rewind uploads before a retry
                for v in files.values():
                    if hasattr(v[1], "seek"):
                        v[1].seek(0)
            r = self.http.request(method, path, headers=headers, **kw)
            if r.status_code != 429 or not retry_429:
                return r
            time.sleep(float(r.headers.get("retry-after") or delay))
            delay = min(delay * 2, 30)
        return r

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, **kw):
        return self.request("POST", path, **kw)

    def put(self, path, **kw):
        return self.request("PUT", path, **kw)

    def patch(self, path, **kw):
        return self.request("PATCH", path, **kw)

    def delete(self, path, **kw):
        return self.request("DELETE", path, **kw)

    def close(self):
        self.http.close()
