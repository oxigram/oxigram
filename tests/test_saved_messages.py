"""Saved Messages past Pyrogram 2.0.106: the chats saved messages came
from, their history, and reaction tags."""

from __future__ import annotations

import asyncio
from datetime import datetime

import oxigram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.types import Chat, Message, Reaction, SavedDialog, SavedReactionTag
from test_message_effects import run

CHANNEL = {"v": 1, "id": -1001234567890, "type": "channel", "title": "News"}


def _message(message_id: int, date: int = 1750000000) -> dict:
    return envelope("hi", chat_id=7, message_id=message_id, date=date)["message"]


def _client(replies=None):
    app = oxigram.Client("t_saved", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies or {})
    object.__setattr__(app, "_client", native)
    return app, native


def test_get_saved_dialogs_pages_from_the_last_dialog():
    pages = [
        [
            {"v": 1, "chat": CHANNEL, "top_message": _message(9, 1750000100), "is_pinned": True},
            {"v": 1, "chat": {**CHANNEL, "id": -1005}, "top_message": _message(5)},
        ],
        [{"v": 1, "chat": {**CHANNEL, "id": -1006}, "top_message": None}],
        [],
    ]
    app, native = _client({"get_saved_dialogs": lambda args: pages.pop(0)})

    async def collect():
        return [dialog async for dialog in app.get_saved_dialogs()]

    dialogs = asyncio.run(collect())
    assert all(isinstance(dialog, SavedDialog) for dialog in dialogs)
    assert isinstance(dialogs[0].chat, Chat) and dialogs[0].is_pinned
    assert isinstance(dialogs[0].top_message, Message) and dialogs[0].top_message.id == 9
    assert dialogs[2].top_message is None and not dialogs[2].is_pinned
    first, second = native.calls
    assert first.args == {
        "offset_date": 0,
        "offset_id": 0,
        "offset_peer_id": None,
        "limit": 100,
        "exclude_pinned": False,
    }
    assert (second["offset_date"], second["offset_id"], second["offset_peer_id"]) == (
        1750000000,
        5,
        -1005,
    )


def test_get_saved_dialogs_limit():
    app, native = _client(
        {"get_saved_dialogs": [{"v": 1, "chat": CHANNEL, "top_message": _message(9)}] * 3}
    )

    async def collect():
        return [d async for d in app.get_saved_dialogs(2, exclude_pinned=True)]

    assert len(asyncio.run(collect())) == 2
    assert native.calls[0]["limit"] == 2 and native.calls[0]["exclude_pinned"] is True


def test_get_saved_history():
    pages = [[_message(9), _message(8)], [_message(7)], []]
    app, native = _client({"get_saved_history": lambda args: pages.pop(0)})

    async def collect():
        return [m async for m in app.get_saved_history(-1001234567890, offset_date=datetime.now())]

    assert [message.id for message in asyncio.run(collect())] == [9, 8, 7]
    first, second, _ = native.calls
    assert first["chat_id"] == -1001234567890 and first["offset_date"] > 0
    assert (second["offset_id"], second["offset_date"]) == (8, 0)


def test_delete_saved_history():
    app, native = _client({"delete_saved_history": True})
    assert run(app.delete_saved_history(-1001234567890)) is True
    assert native.last("delete_saved_history").args == {
        "chat_id": -1001234567890,
        "min_date": None,
        "max_date": None,
    }
    run(app.delete_saved_history(-1001234567890, max_date=datetime.fromtimestamp(100)))
    assert native.last("delete_saved_history")["max_date"] == 100


def test_saved_reaction_tags():
    tags = [
        {"v": 1, "reaction": {"emoji": "👍"}, "title": "Good", "count": 3},
        {"v": 1, "reaction": {"custom_emoji_id": 5}, "title": None, "count": 1},
    ]
    app, native = _client({"get_saved_reaction_tags": tags, "set_saved_reaction_tag_title": True})
    good, custom = run(app.get_saved_reaction_tags())
    assert isinstance(good, SavedReactionTag) and isinstance(good.reaction, Reaction)
    assert (good.reaction.emoji, good.title, good.count) == ("👍", "Good", 3)
    assert (custom.reaction.custom_emoji_id, custom.title) == (5, None)
    assert native.last("get_saved_reaction_tags").args == {"chat_id": None}
    run(app.get_saved_reaction_tags(-1001234567890))
    assert native.last("get_saved_reaction_tags").args == {"chat_id": -1001234567890}

    assert run(app.set_saved_reaction_tag_title("👍", "To read")) is True
    assert native.last("set_saved_reaction_tag_title").args == {
        "reaction": {"emoji": "👍"},
        "title": "To read",
    }
    run(app.set_saved_reaction_tag_title(5, ""))
    assert native.last("set_saved_reaction_tag_title").args == {
        "reaction": {"custom_emoji_id": 5},
        "title": None,
    }
    with pytest.raises(ValueError):
        run(app.set_saved_reaction_tag_title(""))
