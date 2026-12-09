import pytest

from openai.pagination import AsyncNextCursorPage, SyncNextCursorPage


@pytest.mark.parametrize("page_type", [SyncNextCursorPage, AsyncNextCursorPage])
@pytest.mark.parametrize(
    "data, has_more, cursor, expected",
    [
        ([], True, "next", True),
        ([], True, None, False),
        ([], False, "next", False),
        ([], None, "next", False),
        ([1], None, "next", True),
        ([1], False, "next", False),
    ],
)
def test_explicit_continuation_on_empty_page(page_type, data, has_more, cursor, expected):
    page = page_type[int](data=data, has_more=has_more, next=cursor)
    assert page.has_next_page() is expected
