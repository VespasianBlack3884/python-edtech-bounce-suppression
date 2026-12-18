"""Course deadline delivery with a visible suppression decision."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from enum import Enum
from typing import Any, Mapping


class InfraiError(RuntimeError):
    """An error returned in the Infrai response envelope."""

    def __init__(self, error: Any, status: int) -> None:
        self.error = error
        self.status = status
        super().__init__(str(error))


class DeliveryDecision(str, Enum):
    SENT = "sent"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class CourseDeadline:
    course_name: str
    lesson_title: str
    due_date: str
    learner_email: str


@dataclass(frozen=True)
class DeliveryResult:
    decision: DeliveryDecision
    learner_email: str


class InfraiClient:
    def __init__(self, key: str, opener: Any = urllib.request.urlopen) -> None:
        self.key = key
        self.opener = opener

    def _request(self, method: str, path: str, body: Mapping[str, Any] | None = None) -> Mapping[str, Any]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(
            "https://api.infrai.cc" + path,
            data=payload,
            method=method,
            headers={"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"},
        )
        for attempt in range(3):
            try:
                with self.opener(request) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
                    if not envelope.get("ok"):
                        raise InfraiError(envelope.get("error"), status)
                    return envelope
            except urllib.error.HTTPError as exc:
                envelope = json.loads(exc.read().decode("utf-8"))
                if not envelope.get("ok"):
                    if exc.code != 429 or attempt == 2:
                        raise InfraiError(envelope.get("error"), exc.code) from exc
                    retry_after = exc.headers.get("Retry-After")
                    delay = float(retry_after) if retry_after else 2**attempt
                    time.sleep(delay)
                else:
                    return envelope
        raise RuntimeError("request retry exhausted")

    def suppression_check(self, email: str) -> bool:
        # Infrai capability: email.suppression.check
        encoded = urllib.parse.quote(email, safe="")
        result = self._request("GET", f"/v1/email/suppression/check/{encoded}")
        data = result.get("data")
        return bool(data.get("suppressed")) if isinstance(data, Mapping) else bool(data)

    def send(self, to: str, subject: str, html: str) -> str:
        result = self._request("POST", "/v1/email/send", {"to": to, "subject": subject, "html": html})
        data = result.get("data")
        if not isinstance(data, Mapping) or "message_id" not in data:
            raise InfraiError("missing message_id", 200)
        return str(data["message_id"])


class DeliveryService:
    def __init__(self, client: InfraiClient, hard_bounces: set[str] | None = None) -> None:
        self.client = client
        self.hard_bounces = hard_bounces if hard_bounces is not None else set()

    def record_hard_bounce(self, email: str) -> None:
        self.hard_bounces.add(email.lower())

    def deliver_deadline(self, deadline: CourseDeadline) -> DeliveryResult:
        address = deadline.learner_email.lower()
        if address in self.hard_bounces or self.client.suppression_check(address):
            return DeliveryResult(DeliveryDecision.SKIPPED, address)
        self.client.send(
            address,
            f"Deadline reminder: {deadline.course_name}",
            f"<p>Your lesson <strong>{deadline.lesson_title}</strong> is due on {deadline.due_date}.</p>",
        )
        return DeliveryResult(DeliveryDecision.SENT, address)


def service_from_environment() -> DeliveryService:
    key = os.environ["INFRAI_API_KEY"]
    return DeliveryService(InfraiClient(key))
