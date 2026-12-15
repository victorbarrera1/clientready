"""Hide secrets before anything leaves your machine."""

from __future__ import annotations

import re
from typing import Any

MASK = "[REDACTED]"

PATTERNS = [
    re.compile(r"sk-(?:proj-|ant-)?[A-Za-z0-9_\-]{16,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bxox[abposr]-[A-Za-z0-9\-]{10,}\b"),
    re.compile(r"(?<=hooks\.slack\.com/services/)[A-Za-z0-9/_\-]{8,}"),
    re.compile(r"(?<=discord\.com/api/webhooks/)[A-Za-z0-9/_\-]{8,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}\b"),
    re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-~+/]{12,}=*"),
    re.compile(r"(?i)(?<=[?&]key=)[^&\s\"']{8,}"),
    re.compile(r"(?i)(?<=[?&]token=)[^&\s\"']{8,}"),
    re.compile(r"(?i)(?<=[?&]api_key=)[^&\s\"']{8,}"),
    re.compile(r"(?i)(?<=[?&]apikey=)[^&\s\"']{8,}"),
    re.compile(r"(?i)(?<=[?&]access_token=)[^&\s\"']{8,}"),
]
SECRET_KEYS = re.compile(r"(?i)^(api[_-]?key|apikey|secret|password|passwd|token|access[_-]?token|authorization|x-api-key)$")


def redact_text(text: str) -> tuple[str, int]:
    count = 0
    for pattern in PATTERNS:
        text, n = pattern.subn(MASK, text)
        count += n
    return text, count


def redact(value: Any, _key: str = "") -> tuple[Any, int]:
    """Return a copy of value with secrets masked, and how many were masked."""
    if isinstance(value, dict):
        total = 0
        out: dict[str, Any] = {}
        # n8n header/query lists look like {"name": "Authorization", "value": "..."}
        named = str(value.get("name", "")) if "value" in value else ""
        for key, item in value.items():
            if key == "value" and named and SECRET_KEYS.match(named) and isinstance(item, str) and item:
                if not item.startswith("={{") and item != MASK:
                    out[key] = MASK
                    total += 1
                    continue
            new, n = redact(item, key)
            out[key] = new
            total += n
        return out, total
    if isinstance(value, list):
        total = 0
        items = []
        for item in value:
            new, n = redact(item, _key)
            items.append(new)
            total += n
        return items, total
    if isinstance(value, str):
        if SECRET_KEYS.match(_key) and value and not value.startswith("={{") and value != MASK:
            return MASK, 1
        return redact_text(value)
    return value, 0
