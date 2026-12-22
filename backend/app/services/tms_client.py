
"""Small resilient client for the Dellivery mock TMS."""
import os
import time
import uuid
from collections import deque
from threading import Lock
from typing import Any

import requests
from dotenv import load_dotenv

load_dotenv()


class RateLimiter:
    """Conservative sliding-window limiter: max 28 calls/minute per process."""

    def __init__(self, limit: int = 28, window_seconds: int = 60):
        self.limit = limit
        self.window = window_seconds
        self.calls = deque()
        self.lock = Lock()

    def wait(self) -> None:
        while True:
            with self.lock:
                now = time.monotonic()

                while self.calls and now - self.calls[0] >= self.window:
                    self.calls.popleft()

                if len(self.calls) < self.limit:
                    self.calls.append(now)
                    return

                delay = self.window - (now - self.calls[0]) + 0.05

            time.sleep(max(delay, 0.05))


class TMSClient:
    # Shared by every client instance in this worker process.
    _shared_limiter = RateLimiter(limit=20)

    def __init__(self, base_url: str | None = None, api_key: str | None = None):
        self.base_url = (
            base_url
            or os.getenv(
                "TMS_BASE_URL",
                "https://d2fx6o52qv8n2b.cloudfront.net"
            )
        ).rstrip("/")

        self.api_key = api_key or os.getenv("TMS_API_KEY", "")
        self.session = requests.Session()
        self.limiter = self._shared_limiter

    def request(
        self,
        method: str,
        path: str,
        *,
        params=None,
        json=None,
        idempotency_key=None,
        attempts=5,
        timeout=20
    ) -> Any:

        if not self.api_key:
            raise RuntimeError(
                "TMS_API_KEY is missing. Check backend/.env"
            )

        headers = {
            "Authorization": f"Bearer {self.api_key}"
        }

        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        url = f"{self.base_url}{path}"
        last_error = None

        for attempt in range(attempts):
            self.limiter.wait()

            try:
                response = self.session.request(
                    method,
                    url,
                    headers=headers,
                    params=params,
                    json=json,
                    timeout=timeout
                )

                # Rate limit: retry using Retry-After.
                if response.status_code == 429:
                    last_error = (
                        f"HTTP 429 Too Many Requests: "
                        f"{response.text[:1000]}"
                    )

                    if attempt < attempts - 1:
                        try:
                            wait = int(
                                response.headers.get("Retry-After", "2")
                            )
                        except (TypeError, ValueError):
                            wait = 2

                        time.sleep(max(wait, 1))
                        continue

                    break

                # Server errors: retry with exponential backoff.
                if response.status_code >= 500:
                    last_error = (
                        f"HTTP {response.status_code}: "
                        f"{response.text[:1000]}"
                    )

                    if attempt < attempts - 1:
                        time.sleep(min(2 ** attempt, 12))
                        continue

                    break

                # Other client errors: don't retry.
                if response.status_code >= 400:
                    raise RuntimeError(
                        f"TMS HTTP {response.status_code} "
                        f"for {method} {path}. "
                        f"Response: {response.text[:1000]}"
                    )

                if response.content:
                    try:
                        return response.json()
                    except ValueError:
                        return {"raw_response": response.text}

                return {"ok": True}

            except (requests.Timeout, requests.ConnectionError) as error:
                last_error = (
                    f"{type(error).__name__}: {str(error)}"
                )

                if attempt < attempts - 1:
                    time.sleep(min(2 ** attempt, 12))
                    continue

                break

        raise RuntimeError(
            f"TMS request failed after {attempts} attempts. "
            f"Method: {method}, Path: {path}. "
            f"Last error: {last_error or 'No response received'}"
        )

    def list_ndr(
        self,
        status: str = "open",
        per_page: int = 50
    ) -> list[dict]:

        page, all_events = 1, []

        while page is not None:
            data = self.request(
                "GET",
                "/v1/ndr",
                params={
                    "status": status,
                    "page": page,
                    "per_page": per_page
                },
                # Keep dashboard reads responsive during sandbox outages.
                attempts=2,
                timeout=8
            )

            items = (
                data.get(
                    "items",
                    data.get("ndr", data.get("data", []))
                )
                if isinstance(data, dict)
                else data
            )

            if isinstance(items, list):
                all_events.extend(items)

            page = (
                data.get("next_page")
                if isinstance(data, dict)
                else None
            )

        return all_events

    def get_ndr(self, awb: str) -> dict:
        data = self.request(
            "GET",
            "/v1/ndr",
            params={"awb": awb}
        )

        if isinstance(data, dict) and "items" in data:
            return (data["items"] or [None])[0]

        if isinstance(data, list):
            return (data or [None])[0]

        return data

    def write(
        self,
        awb: str,
        action: str,
        payload: dict,
        operation_id: str | None = None
    ) -> Any:

        # Reuse the same operation ID for retries of one logical action.
        key = operation_id or str(uuid.uuid4())

        paths = {
            "reattempt": f"/v1/shipments/{awb}/reattempt",
            "address": f"/v1/shipments/{awb}/address",
            "payment-mode": f"/v1/shipments/{awb}/payment-mode",
            "rto": f"/v1/shipments/{awb}/rto",
            "opt-out": f"/v1/shipments/{awb}/opt-out",
        }

        if action not in paths:
            raise ValueError(
                f"Unsupported TMS action: {action}"
            )

        return self.request(
            "POST",
            paths[action],
            json=payload,
            idempotency_key=key
        )
