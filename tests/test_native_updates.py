"""The native update stream against the real core, offline: a fresh,
logged-out session streams no updates, so `next_updates` only ever waits."""

from __future__ import annotations

import asyncio

import pytest
from oxigram._oxigram import PyClient


def test_cancelled_next_updates_leaves_the_stream_usable():
    async def main():
        client = PyClient(1, "hash", None)
        await client.start_updates(False)
        # Each cancelled wait must leave the in-flight read recoverable, not
        # wedge the stream ("start_updates() must be called ...").
        for _ in range(3):
            with pytest.raises(TimeoutError):
                await asyncio.wait_for(client.next_updates(), 0.05)
        task = asyncio.create_task(client.next_updates())
        await asyncio.sleep(0.05)
        await client.stop(True)
        # The waiting call ends with the stream, and so does any later one.
        assert await task is None
        assert await client.next_updates() is None
        await client.stop()

    asyncio.run(main())
