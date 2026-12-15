"""Ascending sequential ID generator for HMS domain records."""
from __future__ import annotations

import re


def next_sequence_id(
    model_cls,
    field_name: str,
    prefix: str,
    start: int = 1001,
    width: int = 4,
) -> str:
    """Return the next ascending ID like PREFIX-1001 based on existing rows."""
    pattern = re.compile(rf"^{re.escape(prefix)}-(\d+)$")
    existing = model_cls.objects.filter(
        **{f"{field_name}__startswith": f"{prefix}-"}
    ).values_list(field_name, flat=True)

    max_num = start - 1
    for value in existing:
        if not value:
            continue
        match = pattern.match(str(value).strip())
        if match:
            num = int(match.group(1))
            if num > max_num:
                max_num = num

    next_num = max_num + 1
    return f"{prefix}-{next_num:0{width}d}"
