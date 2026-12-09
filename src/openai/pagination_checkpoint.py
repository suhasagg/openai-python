"""Experimental helpers for resuming cursor/token pagination at page boundaries.

Only a continuation and a caller-supplied scope fingerprint are stored. Pass
the same endpoint identity and non-secret filters on resume. The checkpoint
does not guarantee snapshot consistency or exactly-once processing.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping, TypedDict


class PaginationCheckpoint(TypedDict):
    version: int
    scope_hash: str
    cursor_key: str
    cursor_value: str


def _scope_hash(endpoint: str, filters: Mapping[str, Any]) -> str:
    if not endpoint:
        raise ValueError("An endpoint identity is required")
    if "after" in filters or "page" in filters:
        raise ValueError("Exclude continuation parameters from filters")
    encoded = json.dumps(
        [endpoint, dict(filters)], sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def make_pagination_checkpoint(
    page: Any, *, endpoint: str, filters: Mapping[str, Any]
) -> PaginationCheckpoint | None:
    """Capture the next page's supported parameter; terminal pages return None.

    Supports PageInfo parameter continuations of the form after=<cursor> or
    page=<token>. URL/body continuations and multi-parameter continuations
    are intentionally unsupported rather than silently dropping information.
    """
    scope = _scope_hash(endpoint, filters)
    if not page.has_next_page():
        return None
    info = page.next_page_info()
    params = getattr(info, "params", None)
    if not isinstance(params, Mapping) or len(params) != 1:
        raise ValueError("Unsupported continuation")
    key, value = next(iter(params.items()))
    if key not in ("after", "page") or not isinstance(value, str) or not value:
        raise ValueError("Unsupported continuation")
    return {"version": 1, "scope_hash": scope, "cursor_key": key, "cursor_value": value}


def resume_pagination_params(
    checkpoint: Mapping[str, Any], *, endpoint: str, filters: Mapping[str, Any]
) -> dict[str, Any]:
    """Return the original filters and continuation for an explicit new list call."""
    if checkpoint.get("version") != 1 or checkpoint.get("scope_hash") != _scope_hash(endpoint, filters):
        raise ValueError("Checkpoint version or endpoint/filter scope mismatch")
    key, value = checkpoint.get("cursor_key"), checkpoint.get("cursor_value")
    if key not in ("after", "page") or not isinstance(value, str) or not value:
        raise ValueError("Invalid checkpoint continuation")
    return {**filters, key: value}
