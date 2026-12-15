"""Shared validation and normalization helpers for Medeepovi HMS."""
from __future__ import annotations

import re


def normalize_indian_phone(raw: str, *, required: bool = False) -> str:
    """Validate and normalize a 10-digit Indian phone number with +91 prefix."""
    cleaned = re.sub(r"[\s\-()]", "", (raw or "").strip())
    if not cleaned:
        if required:
            raise ValueError("Phone number is required (10 digits with +91 prefix).")
        return ""

    if cleaned.startswith("+91"):
        digits = cleaned[3:]
    elif cleaned.startswith("91") and len(cleaned) == 12:
        digits = cleaned[2:]
    elif cleaned.startswith("0") and len(cleaned) == 11:
        digits = cleaned[1:]
    else:
        digits = cleaned

    if not re.fullmatch(r"\d{10}", digits):
        raise ValueError("Phone number must be exactly 10 digits (prefix +91).")
    return f"+91{digits}"
