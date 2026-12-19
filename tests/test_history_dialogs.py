"""`Client.get_chat_history` / `Client.get_dialogs` — Pyrogram's generator
contracts (paging, offsets, limits) and the `Dialog` type, with a mock
native client standing in for the core (everything real is
``test_live_telegram.py``)."""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone

from conftest import NativeRecorder
from oxigram import Client
from oxigram.types import Dialog, Message, User


def message_dict(message_id, text, chat_id=111, date=1750000000, **overrides):
    """A schema `message` dict the way the native core emits one."""
    message = {
        "v": 1,
        "id": message_id,
        "text": text,
        "caption": None,
        "date": date,
        "outgoing": False,
        "service": False,
        "chat": {
            "v": 1,
            "id": chat_id,
            "type": "private",
            "title": None,
            "username": None,
            "first_name": "Alice",
            "last_name": None,
        },
        "from_user": None,
        "sender_chat": None,
        "reply_to_message_id": None,
        "media": False,
    }
    message.update(overrides)
    return message


def dialog_dict(chat_id, chat_type, title, top, unread=0, pinned=False, unread_mark=False):
    """A schema `dialog` dict the way the native core emits one."""
    return {
        "v": 1,
        "chat": {
            "v": 1,
            "id": chat_id,
            "type": chat_type,
            "title": title,
            "username": None,
            "first_name": None if chat_type != "private" else title,
            "last_name": None,
        },
        "top_message": top,
        "unread_messages_count": unread,
        "unread_mentions_count": 2 if unread else 0,
        "unread_mark": unread_mark,
        "is_pinned": pinned,
    }


class HistoryStore:
    """The native history/dialog replies: id-keyed message and dialog stores
    answering with the windows `messages.getHistory` / `messages.getDialogs`
    would serve."""

    def __init__(self, messages, dialogs):
        # messages: newest first; dialogs: newest first
        self.messages = sorted(messages, key=lambda m: m["id"], reverse=True)
        self.dialogs = dialogs

    def get_chat_history(self, params):
        window = self.messages
        if params["offset_id"]:
            window = [m for m in window if m["id"] < params["offset_id"]]
        start = max(params["offset"], 0)
        return json.dumps(window[start : start + params["limit"]])

    def get_chat_history_count(self, params):
        return len(self.messages)

    def get_dialogs(self, params):
        window = self.dialogs
        offset_date, offset_id = params["offset_date"], params["offset_id"]
        if offset_id:
            window = [
                d
                for d in window
                if (d["top_message"]["date"], d["top_message"]["id"]) < (offset_date, offset_id)
            ]
        return json.dumps(window[: params["limit"]])

    def get_dialogs_count(self, params):
        if params["pinned_only"]:
            return len([d for d in self.dialogs if d["is_pinned"]])
        return len(self.dialogs)


def _client(messages=(), dialogs=(), me_id=None):
    app = Client("t_history_dialogs", api_id=1, api_hash="h", workers=1)
    store = HistoryStore(list(messages), list(dialogs))
    native = NativeRecorder(
        {
            "get_chat_history": store.get_chat_history,
            "get_chat_history_count": store.get_chat_history_count,
            "get_dialogs": store.get_dialogs,
            "get_dialogs_count": store.get_dialogs_count,
        }
    )
    object.__setattr__(app, "_client", native)
    if me_id is not None:
        app.me = User(id=me_id, first_name="Me")
    return app, native


def _calls(native):
    return [(call.name, call.args) for call in native.calls]


def _history(chat_id, limit, offset, offset_id, offset_date):
    """The expected native `get_chat_history` call, every parameter named."""
    return (
        "get_chat_history",
        {
            "chat_id": chat_id,
            "limit": limit,
            "offset": offset,
            "offset_id": offset_id,
            "offset_date": offset_date,
        },
    )


def _dialogs(offset_date, offset_id, offset_peer_id, limit):
    """The expected native `get_dialogs` call, every parameter named."""
    return (
        "get_dialogs",
        {
            "offset_date": offset_date,
            "offset_id": offset_id,
            "offset_peer_id": offset_peer_id,
            "limit": limit,
        },
    )


def history(n):
    """n messages, oldest id 1 (so newest come out first)."""
    return [message_dict(i, f"m{i}") for i in range(1, n + 1)]


# -- get_chat_history ---------------------------------------------------------------


def test_get_chat_history_pages_tracking_the_offset_id():
    app, native = _client(history(250))

    async def main():
        seen = [m.id async for m in app.get_chat_history(111)]
        assert seen == list(range(250, 0, -1))
        # each window after the previous one's last message, and a final
        # empty window ends the iteration (Pyrogram keeps going until one)
        assert _calls(native) == [
            _history(111, 100, 0, 0, 0),
            _history(111, 100, 0, 151, 0),
            _history(111, 100, 0, 51, 0),
            _history(111, 100, 0, 1, 0),
        ]

    asyncio.run(main())


def test_get_chat_history_limit_stops_the_generator_early():
    app, native = _client(history(10))

    async def main():
        seen = [m.text async for m in app.get_chat_history(111, limit=5)]
        assert seen == ["m10", "m9", "m8", "m7", "m6"]
        assert len(native.calls) == 1

    asyncio.run(main())


def test_get_chat_history_resolves_usernames_and_me():
    app, native = _client(history(2), me_id=999)

    async def main():
        assert [m.id async for m in app.get_chat_history("me")] == [2, 1]
        assert _calls(native)[0] == _history(999, 100, 0, 0, 0)
        assert [m.id async for m in app.get_chat_history(111)] == [2, 1]
        assert _calls(native)[2] == _history(111, 100, 0, 0, 0)

    asyncio.run(main())


def test_get_chat_history_chunk_marshals_offset_and_date():
    from oxigram.client.methods.get_chat_history import _get_chunk

    app, native = _client(history(6))

    async def main():
        when = datetime(2024, 5, 4, tzinfo=timezone.utc)
        got = await _get_chunk(
            app,
            chat_id=111,
            limit=2,
            offset=2,
            from_message_id=5,
            from_date=when,
        )
        assert [m.id for m in got] == [2, 1]
        assert _calls(native) == [_history(111, 2, 2, 5, int(when.timestamp()))]

    asyncio.run(main())


def test_get_chat_history_count_delegates():
    app, native = _client(history(42))

    async def main():
        assert await app.get_chat_history_count(111) == 42
        assert _calls(native) == [("get_chat_history_count", {"chat_id": 111})]

    asyncio.run(main())


# -- get_dialogs --------------------------------------------------------------------


def three_dialogs():
    """Three dialogs, newest top message first."""
    return [
        dialog_dict(
            -100123,
            "supergroup",
            "Team",
            message_dict(30, "team top", chat_id=-100123, date=300),
            unread=7,
        ),
        dialog_dict(
            -77, "group", "Pals", message_dict(20, "pals top", chat_id=-77, date=200), unread=0
        ),
        dialog_dict(
            555,
            "private",
            "Bob",
            message_dict(10, "bob top", chat_id=555, date=100),
            unread=1,
            unread_mark=True,
        ),
    ]


def test_get_dialogs_parses_fields_and_caches_the_top_message():
    app, _ = _client(dialogs=three_dialogs()[:1])

    async def main():
        dialogs = [d async for d in app.get_dialogs()]
        assert len(dialogs) == 1
        dialog = dialogs[0]
        assert isinstance(dialog, Dialog)
        assert dialog.chat.id == -100123
        assert dialog.chat.type == "supergroup"
        assert dialog.chat.title == "Team"
        assert isinstance(dialog.top_message, Message)
        assert dialog.top_message.text == "team top"
        assert dialog.unread_messages_count == 7
        assert dialog.unread_mentions_count == 2
        assert dialog.unread_mark is False
        assert dialog.is_pinned is False
        # the parsed top message rides the message cache, like Pyrogram's
        assert app.message_cache[(-100123, 30)] is dialog.top_message

    asyncio.run(main())


def many_dialogs(n):
    """n dialogs, newest top message first (chat id 1000+i, top id and date i)."""
    return [
        dialog_dict(
            1000 + i,
            "private",
            f"Chat {i}",
            message_dict(i, f"top {i}", chat_id=1000 + i, date=i),
        )
        for i in range(n, 0, -1)
    ]


def test_get_dialogs_pages_by_the_top_message_position():
    app, native = _client(dialogs=many_dialogs(150))

    async def main():
        seen = [d.chat.id async for d in app.get_dialogs()]
        assert seen == list(range(1150, 1000, -1))
        # each window after the last dialog's top message (its date, its
        # id, its chat), and a final empty window ends the iteration
        assert _calls(native) == [
            _dialogs(0, 0, None, 100),
            _dialogs(51, 51, 1051, 100),
            _dialogs(1, 1, 1001, 100),
        ]

    asyncio.run(main())


def test_get_dialogs_limit_stops_the_generator_early():
    app, native = _client(dialogs=three_dialogs())

    async def main():
        seen = [d.chat.id async for d in app.get_dialogs(limit=2)]
        assert seen == [-100123, -77]
        assert len(native.calls) == 1

    asyncio.run(main())


def test_get_dialogs_end_without_a_top_message():
    page = [*three_dialogs()[:2], dialog_dict(555, "private", "Bob", None)]
    app, native = _client(dialogs=page)

    async def main():
        seen = [d.chat.id async for d in app.get_dialogs()]
        # the whole page is served, but there is no position to continue
        # from, so the iteration ends there
        assert seen == [-100123, -77, 555]
        assert len(native.calls) == 1

    asyncio.run(main())


def test_get_dialogs_count_pinned_passthrough():
    dialogs = [
        *three_dialogs(),
        dialog_dict(
            9, "private", "Pinned Pal", message_dict(1, "x", chat_id=9, date=50), pinned=True
        ),
    ]
    app, native = _client(dialogs=dialogs)

    async def main():
        assert await app.get_dialogs_count() == 4
        assert await app.get_dialogs_count(pinned_only=True) == 1
        assert _calls(native) == [
            ("get_dialogs_count", {"pinned_only": False}),
            ("get_dialogs_count", {"pinned_only": True}),
        ]

    asyncio.run(main())


def test_dialog_repr_and_client_binding():
    app, _ = _client(dialogs=three_dialogs()[:1])

    async def main():
        dialog = None
        async for d in app.get_dialogs():
            dialog = d
        assert dialog is not None
        assert dialog.client is app
        assert "top_message_id=30" in repr(dialog)
        unbound = Dialog(chat=dialog.chat, top_message=dialog.top_message)
        assert unbound.is_pinned is False
        assert unbound.top_message is not None
        try:
            unbound.client  # noqa: B018
            raise AssertionError("unbound Dialog.client should raise")
        except ConnectionError:
            pass

    asyncio.run(main())
