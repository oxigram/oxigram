"""Chat administration methods against a mock native client: each maps its
Pyrogram arguments onto the native call and answers what Pyrogram does."""

from __future__ import annotations

import asyncio
import json

import pytest
from conftest import NativeRecorder
from oxigram import Client, errors


def _client(**replies) -> tuple[Client, NativeRecorder]:
    app = Client("t_chat_admin", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(coro):
    return asyncio.run(coro)


@pytest.mark.parametrize(
    ("method", "args", "native_args"),
    [
        ("set_chat_title", (-100, "T"), {"chat_id": -100, "title": "T"}),
        ("set_chat_description", (-100, "D"), {"chat_id": -100, "description": "D"}),
        (
            "set_chat_protected_content",
            (-100, True),
            {"chat_id": -100, "enabled": True},
        ),
        ("set_slow_mode", (-100, 30), {"chat_id": -100, "seconds": 30}),
        ("set_slow_mode", (-100, None), {"chat_id": -100, "seconds": 0}),
        ("delete_chat_photo", (-100,), {"chat_id": -100}),
        (
            "set_administrator_title",
            (-100, 5, "boss"),
            {"chat_id": -100, "user_id": 5, "title": "boss"},
        ),
    ],
)
def test_setters_return_true(method, args, native_args):
    app, native = _client()
    assert run(getattr(app, method)(*args)) is True
    assert native.last(method).args == native_args


@pytest.mark.parametrize(
    ("method", "args", "native_args"),
    [
        ("set_chat_username", (-100, None), {"chat_id": -100, "username": ""}),
        ("set_chat_username", (-100, "name"), {"chat_id": -100, "username": "name"}),
        ("mark_chat_unread", (7,), {"chat_id": 7}),
        ("set_send_as_chat", (-100, -200), {"chat_id": -100, "send_as_chat_id": -200}),
        ("delete_user_history", (-100, 5), {"chat_id": -100, "user_id": 5}),
    ],
)
def test_methods_answer_the_native_bool(method, args, native_args):
    for answer in (True, False):
        app, native = _client(**{method: answer})
        assert run(getattr(app, method)(*args)) is answer
        assert native.last(method).args == native_args


@pytest.mark.parametrize(("method", "folder"), [("archive_chats", 1), ("unarchive_chats", 0)])
def test_archive_takes_one_chat_or_several(method, folder):
    app, native = _client()
    assert run(getattr(app, method)(7)) is True
    assert native.last("set_chats_folder").args == {"chat_ids": [7], "folder_id": folder}
    assert run(getattr(app, method)([7, -100])) is True
    assert native.last("set_chats_folder").args == {"chat_ids": [7, -100], "folder_id": folder}


def test_a_wrong_peer_kind_raises_value_error():
    from oxigram._oxigram import OxigramError

    def wrong_kind(_params):
        raise OxigramError(
            json.dumps({"kind": "value", "message": 'The chat_id "7" belongs to a user'})
        )

    app = Client("t_chat_admin", api_id=1, api_hash="h", workers=1)

    class Native(NativeRecorder):
        def __getattr__(self, name):
            call = super().__getattr__(name)

            async def failing(*args, **kwargs):
                await call(*args, **kwargs)
                wrong_kind(None)

            return failing

    object.__setattr__(app, "_client", Native())
    with pytest.raises(ValueError, match="belongs to a user"):
        run(app.set_chat_title(7, "T"))
    assert not isinstance(errors.from_native('{"kind": "value", "message": "x"}'), errors.RPCError)
