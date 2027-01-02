"""Email delivery abstraction boundary (Phase 3 Task 3.3).

Never fakes delivery success or logs plaintext verification/reset tokens.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True)
class EmailMessage:
    to_email: str
    subject: str
    body_text: str
    purpose: str
    raw_token: str


@dataclass(frozen=True)
class EmailDeliveryResult:
    delivered: bool
    provider: str
    detail: str


class EmailSender(Protocol):
    def send(self, message: EmailMessage) -> EmailDeliveryResult: ...


class UnconfiguredEmailSender:
    """Fail-honest default when no SMTP/transactional email provider is configured."""

    def send(self, message: EmailMessage) -> EmailDeliveryResult:
        logger.info(
            "email_delivery_skipped_unconfigured",
            purpose=message.purpose,
            provider="disabled",
        )
        return EmailDeliveryResult(
            delivered=False,
            provider="disabled",
            detail="Email delivery provider is not configured on this server.",
        )


class InMemoryEmailSink:
    """Test-only sink capturing outbound messages without writing to stdout/logs."""

    def __init__(self) -> None:
        self.sent: list[EmailMessage] = []

    def send(self, message: EmailMessage) -> EmailDeliveryResult:
        self.sent.append(message)
        return EmailDeliveryResult(
            delivered=True,
            provider="in_memory_test_sink",
            detail="Captured by test sink.",
        )
