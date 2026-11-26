"""Small Infrai HTTP client used by the bounce decision service."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


@dataclass
class InfraiClient:
    base_url: str = "https://api.infrai.cc"
    api_key: str | None = None
    opener: Any = urllib.request.urlopen

    def __post_init__(self) -> None:
        self.api_key = self.api_key or os.environ.get("INFRAI_API_KEY")
        if not self.api_key:
            raise ValueError("INFRAI_API_KEY is required")

    def _request(self, method: str, path: str, payload: dict[str, Any] | None = None, extra_headers: dict[str, str] | None = None) -> dict[str, Any]:
        body = json.dumps(payload).encode() if payload is not None else None
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json", **(extra_headers or {})}
        for attempt in range(4):
            request = urllib.request.Request(self.base_url + path, data=body, headers=headers, method=method)
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode())
            except urllib.error.HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode())
                if status == 429 and attempt < 3:
                    delay = float(error.headers.get("Retry-After", 2**attempt))
                    time.sleep(delay)
                    continue
                if status >= 500:
                    raise InfraiError("HTTP_ERROR", envelope, status) from error
            except (urllib.error.URLError, TimeoutError) as error:
                if attempt == 3:
                    raise RuntimeError("Infrai transport failed") from error
                time.sleep(2**attempt)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, status)
            return envelope
        raise RuntimeError("request attempts exhausted")

    def suppression_check(self, email: str) -> dict[str, Any]:
        # email.suppression.check is the capability represented by this method.
        return self._request("GET", f"/v1/email/suppression/check/{email}")

    def suppression_add(self, email: str, reason: str) -> dict[str, Any]:
        return self._request("POST", "/v1/email/suppression/add", {"email": email, "reason": reason})

    def send_email(self, to: str, subject: str, body: str, request_id: str) -> dict[str, Any]:
        payload = {"to": to, "subject": subject, "body": body}
        return self._request("POST", "/v1/email/send", payload, {"Idempotency-Key": request_id})
