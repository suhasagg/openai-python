import pytest

from openai._streaming import SSEDecoder


@pytest.mark.parametrize("chunks", [[b"\xef\xbb\xbfdata: 1\n\n"], [b"\xef", b"\xbb\xbfdata: 1\n\n"]])
def test_leading_bom(chunks):
    assert [event.data for event in SSEDecoder().iter_bytes(iter(chunks))] == ["1"]


@pytest.mark.asyncio
async def test_split_bom_async():
    async def chunks():
        yield b"\xef"
        yield b"\xbb\xbfdata: 1\n\n"
    assert [event.data async for event in SSEDecoder().aiter_bytes(chunks())] == ["1"]


def test_later_bom_preserved_and_decoder_reusable():
    decoder = SSEDecoder()
    assert [event.data for event in decoder.iter_bytes(iter([b"data: 1\n\ndata: \xef\xbb\xbf2\n\n"]))] == ["1", "\ufeff2"]
    assert [event.data for event in decoder.iter_bytes(iter([b"\xef\xbb\xbfdata: 3\n\n"]))] == ["3"]
