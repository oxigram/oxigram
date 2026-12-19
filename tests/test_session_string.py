"""Pyrogram session strings: every layout reads, and a string imported
into a session exports back unchanged (through the real native core, no
network)."""

from __future__ import annotations

import asyncio
import base64
import os
import struct

import pytest
from oxigram import Client, bridge, session_string, types
from oxigram.client.methods.connect import _import_session_string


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


def test_a_session_string_round_trips_through_a_session_file(tmp_path):
    key = os.urandom(256)
    original = session_string.pack(session_string.SessionString(2, 12345, False, key, 777, True))
    path = tmp_path / "s.oxigram.session"
    _import_session_string(bridge.load_native(), original, path)
    assert path.exists()

    app = Client("s", api_id=12345, api_hash="h", workdir=str(tmp_path))
    native = bridge.load_native().PyClient(12345, "h", str(path))
    object.__setattr__(app, "_client", native)
    app.me = types.User(id=777, is_bot=True)
    try:
        assert native.export_auth_key() == (2, key)
        assert asyncio.run(app.export_session_string()) == original
    finally:
        asyncio.run(native.stop(False))


def test_test_mode_strings_are_refused(tmp_path):
    text = session_string.pack(session_string.SessionString(2, 1, True, bytes(256), 1, False))
    with pytest.raises(ValueError, match="test-mode"):
        _import_session_string(bridge.load_native(), text, tmp_path / "t.session")


def test_session_string_and_in_memory_are_accepted_without_warnings(caplog):
    app = Client("m", api_id=1, api_hash="h", session_string="x", in_memory=True)
    assert app.session_string == "x"
    assert app.in_memory is True
    assert "has no effect" not in caplog.text
