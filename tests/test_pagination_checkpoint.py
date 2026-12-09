import json

import pytest

from openai.pagination import AsyncNextCursorPage, SyncNextCursorPage, SyncTokenPage
from openai.pagination_checkpoint import make_pagination_checkpoint, resume_pagination_params


@pytest.mark.parametrize(
    "page_type, key", [(SyncNextCursorPage, "after"), (AsyncNextCursorPage, "after"), (SyncTokenPage, "page")]
)
def test_round_trip(page_type, key):
    filters = {"limit": 10}
    page = page_type[int](data=[1], has_more=True, next="cursor2")
    checkpoint = make_pagination_checkpoint(page, endpoint="jobs.list", filters=filters)
    assert checkpoint is not None
    restored = json.loads(json.dumps(checkpoint))
    assert resume_pagination_params(restored, endpoint="jobs.list", filters=filters) == {
        "limit": 10, key: "cursor2"
    }
    with pytest.raises(ValueError, match="scope mismatch"):
        resume_pagination_params(restored, endpoint="jobs.list", filters={"limit": 20})
    with pytest.raises(ValueError, match="scope mismatch"):
        resume_pagination_params(restored, endpoint="other.list", filters=filters)


def test_terminal_page():
    page = SyncNextCursorPage[int](data=[1], has_more=False, next="cursor2")
    assert make_pagination_checkpoint(page, endpoint="jobs.list", filters={}) is None


def test_resume_rejects_tampered_cursor():
    page = SyncNextCursorPage[int](data=[1], has_more=True, next="cursor2")
    checkpoint = make_pagination_checkpoint(page, endpoint="jobs.list", filters={})
    assert checkpoint is not None
    tampered = {**checkpoint, "cursor_key": "api_key"}
    with pytest.raises(ValueError, match="Invalid checkpoint"):
        resume_pagination_params(tampered, endpoint="jobs.list", filters={})
