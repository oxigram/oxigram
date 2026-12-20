"""Name and profile colors, channel emoji statuses and collectible
usernames, past Pyrogram 2.0.106."""

from __future__ import annotations

from datetime import datetime

import oxigram
from conftest import NativeRecorder
from oxigram.types import EmojiStatus
from test_message_effects import run


def _client():
    app = oxigram.Client("t_colors", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=True)
    object.__setattr__(app, "_client", native)
    return app, native


def test_update_color():
    app, native = _client()
    assert run(app.update_color(5, 99)) is True
    assert native.last("update_color").args == {
        "color": 5,
        "background_emoji_id": 99,
        "for_profile": False,
    }
    run(app.update_color(None, for_profile=True))
    assert native.last("update_color").args == {
        "color": None,
        "background_emoji_id": None,
        "for_profile": True,
    }


def test_update_chat_color():
    app, native = _client()
    native.default = None
    assert run(app.update_chat_color(-1001234567890, 3, for_profile=True)) is True
    assert native.last("update_chat_color").args == {
        "chat_id": -1001234567890,
        "color": 3,
        "background_emoji_id": None,
        "for_profile": True,
    }


def test_set_chat_emoji_status():
    app, native = _client()
    native.default = None
    until = datetime.fromtimestamp(2000000000)
    status = EmojiStatus(custom_emoji_id=77, until_date=until)
    assert run(app.set_chat_emoji_status(-1001234567890, status)) is True
    assert native.last("set_chat_emoji_status").args == {
        "chat_id": -1001234567890,
        "custom_emoji_id": 77,
        "until_date": 2000000000,
    }
    run(app.set_chat_emoji_status(-1001234567890))
    assert native.last("set_chat_emoji_status")["custom_emoji_id"] is None


def test_usernames():
    app, native = _client()
    assert run(app.toggle_username("@rare", False)) is True
    assert native.last("toggle_username").args == {
        "username": "rare",
        "active": False,
        "chat_id": None,
    }
    run(app.toggle_username("alias", True, chat_id=-1001234567890))
    assert native.last("toggle_username")["chat_id"] == -1001234567890
    run(app.toggle_username("alias", True, chat_id="me"))
    assert native.last("toggle_username")["chat_id"] is None

    assert run(app.reorder_usernames(["main", "@rare"])) is True
    assert native.last("reorder_usernames").args == {"order": ["main", "rare"], "chat_id": None}
    run(app.reorder_usernames(["a"], chat_id=-1001234567890))
    assert native.last("reorder_usernames")["chat_id"] == -1001234567890
