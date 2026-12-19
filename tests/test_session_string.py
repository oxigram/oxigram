"""Pyrogram session strings: every layout reads, and a string a client
starts from stays in memory and exports back unchanged (through the real
native core, no network)."""

from __future__ import annotations

import asyncio
import base64
import os
import struct

import pytest
from oxigram import Client, session_string


def test_current_and_old_layouts_unpack():
    key = os.urandom(256)
    current = session_string.SessionString(2, 12345, False, key, 777, True)
    assert session_string.unpack(session_string.pack(current)) == current

    for layout, user_id in ((">B?256sI?", 2**31 - 1), (">B?256sQ?", 2**40)):
        text = base64.urlsafe_b64encode(struct.pack(layout, 4, False, key, user_id, False))
        old = session_string.unpack(text.decode().rstrip("="))
        assert (old.dc_id, old.api_id, old.auth_key, old.user_id) == (4, None, key, user_id)

    with pytest.raises(ValueError):
        session_string.unpack("bm90IGEgc2Vzc2lvbg")
    with pytest.raises(ValueError):
        session_string.unpack("!!!")


@pytest.mark.parametrize("test_mode", [False, True])
def test_a_session_string_stays_in_memory_and_round_trips(tmp_path, test_mode):
    """As Pyrogram's MemoryStorage: no file is written, the client starts
    signed in, and the string exports back as given (test mode too)."""
    key = os.urandom(256)
    original = session_string.pack(
        session_string.SessionString(2, 12345, test_mode, key, 777, True)
    )
    app = Client("s", api_id=12345, api_hash="h", workdir=str(tmp_path), session_string=original)

    async def main():
        assert await app.connect() is True
        try:
            assert await app.export_session_string() == original
        finally:
            await app.disconnect()

    asyncio.run(main())
    assert list(tmp_path.iterdir()) == []


def test_an_old_session_string_exports_with_the_client_api_id(tmp_path):
    key = os.urandom(256)
    old = base64.urlsafe_b64encode(struct.pack(">B?256sQ?", 4, False, key, 777, False))
    app = Client("s", api_id=12345, api_hash="h", session_string=old.decode().rstrip("="))

    async def main():
        await app.connect()
        try:
            exported = session_string.unpack(await app.export_session_string())
        finally:
            await app.disconnect()
        assert exported == session_string.SessionString(4, 12345, False, key, 777, False)

    asyncio.run(main())


def test_session_string_and_in_memory_are_accepted_without_warnings(caplog):
    app = Client("m", api_id=1, api_hash="h", session_string="x", in_memory=True)
    assert app.session_string == "x"
    assert app.in_memory is True
    assert "has no effect" not in caplog.text
