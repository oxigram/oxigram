"""`Client.get_messages` and the `Message._parse` reply resolution —
Pyrogram's `replies=1` contract, with a mock native client standing in
for the core (everything real is `test_live_telegram.py`)."""

from __future__ import annotations

import asyncio
import json

import pytest
from conftest import NativeRecorder
from oxigram import Client, errors
from oxigram.types import Message


def message_dict(message_id, text, reply_to=None, chat_id=111, **overrides):
    """A schema `message` dict the way the native core emits one."""
    message = {
        "v": 1,
        "id": message_id,
        "text": text,
        "caption": None,
        "date": 1750000000,
        "outgoing": False,
        "service": None,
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
        "reply_to_message_id": reply_to,
        "media": False,
    }
    message.update(overrides)
    return message


class MessageStore:
    """The native `get_messages` reply: an id -> message-dict store.

    Reply lookups (`reply_to_message_ids`) answer with the message those
    ids reply to — the wire's `InputMessageReplyTo` behavior — and ids the
    store does not know come back as `messageEmpty` stubs, like Telegram
    answers deleted messages."""

    def __init__(self, messages):
        self.messages = messages
        self.reply_error = None

    def __call__(self, params):
        message_ids = params["message_ids"]
        reply_to_message_ids = params["reply_to_message_ids"]
        if reply_to_message_ids:
            if self.reply_error is not None:
                raise self.reply_error
            targets = []
            for reply_id in reply_to_message_ids:
                replying = self.messages.get(reply_id)
                if replying is None or replying.get("reply_to_message_id") is None:
                    # the wire's answer to "the reply of a message that
                    # has none"
                    raise errors.MessageIdsEmpty
                targets.append(self.messages[replying["reply_to_message_id"]])
            return json.dumps(targets)
        assert message_ids, "the native layer is never called without ids"
        return json.dumps(
            [self.messages.get(i) or message_dict(i, None, empty=True) for i in message_ids]
        )


def _client(messages):
    app = Client("t_get_messages", api_id=1, api_hash="h", workers=1)
    store = MessageStore(messages)
    native = NativeRecorder({"get_messages": store})
    object.__setattr__(app, "_client", native)
    return app, native, store


def _calls(native):
    return [(call.name, call.args) for call in native.calls]


def _lookup(message_ids=None, reply_to_message_ids=None, chat_id=111):
    """The expected native `get_messages` call, every parameter named."""
    return (
        "get_messages",
        {
            "chat_id": chat_id,
            "message_ids": message_ids,
            "reply_to_message_ids": reply_to_message_ids,
        },
    )


def test_get_messages_by_id_marshals_the_lookup():
    app, native, _store = _client({5: message_dict(5, "hello")})

    async def main():
        message = await app.get_messages(111, 5)
        assert isinstance(message, Message)
        assert message.id == 5
        assert message.text == "hello"
        # a single id is one native id-lookup call
        assert _calls(native) == [_lookup([5])]

    asyncio.run(main())


def test_get_messages_list_form_and_missing_single():
    app, native, _store = _client({5: message_dict(5, "hello")})

    async def main():
        assert await app.get_messages(111, [5]) == [
            Message._from_dict(app, message_dict(5, "hello"))
        ]
        # an id the chat no longer has answers as `messageEmpty`:
        # Pyrogram's Message(empty=True)
        missing = await app.get_messages(111, 9)
        assert missing.empty is True
        assert missing.id == 9
        assert missing.text is None
        assert _calls(native) == [_lookup([5]), _lookup([9])]

    asyncio.run(main())


def test_get_messages_without_ids_raises():
    app, _native, _store = _client({})

    async def main():
        with pytest.raises(ValueError):
            await app.get_messages(111)

    asyncio.run(main())


def test_reply_lookup_passes_the_replying_ids():
    store = {
        5: message_dict(5, "a reply", reply_to=3),
        3: message_dict(3, "original"),
    }
    app, native, _store = _client(store)

    async def main():
        message = await app.get_messages(111, reply_to_message_ids=5)
        assert message.id == 3
        assert message.text == "original"
        assert _calls(native) == [_lookup(reply_to_message_ids=[5])]

    asyncio.run(main())


def test_replies_wire_the_reply_to_message_batched():
    store = {
        5: message_dict(5, "a reply", reply_to=3),
        6: message_dict(6, "plain"),
        3: message_dict(3, "original"),
    }
    app, native, _store = _client(store)

    async def main():
        messages = await app.get_messages(111, [5, 6])
        # the id lookup first, then one batched reply fetch by reply-to ids
        assert _calls(native) == [_lookup([5, 6]), _lookup(reply_to_message_ids=[5])]
        assert messages[0].reply_to_message is not None
        assert messages[0].reply_to_message.id == 3
        assert messages[0].reply_to_message.text == "original"
        # messages that are not replies keep the field unset
        assert messages[1].reply_to_message is None

    asyncio.run(main())


def test_replies_zero_skips_the_fetch():
    app, native, _store = _client({5: message_dict(5, "a reply", reply_to=3)})

    async def main():
        message = await app.get_messages(111, 5, replies=0)
        assert message.reply_to_message is None
        assert _calls(native) == [_lookup([5])]

    asyncio.run(main())


def test_replies_chain_follows_the_whole_thread():
    store = {
        5: message_dict(5, "bottom", reply_to=4),
        4: message_dict(4, "middle", reply_to=3),
        3: message_dict(3, "top"),
    }
    app, native, _store = _client(store)

    async def main():
        message = await app.get_messages(111, 5, replies=-1)
        assert message.reply_to_message.id == 4
        assert message.reply_to_message.reply_to_message is not None
        assert message.reply_to_message.reply_to_message.id == 3
        # one lookup per chain level, batched by level
        assert _calls(native) == [
            _lookup([5]),
            _lookup(reply_to_message_ids=[5]),
            _lookup(reply_to_message_ids=[4]),
        ]

    asyncio.run(main())


def test_deleted_messages_parse_with_the_empty_flag():
    app, _native, _store = _client({})

    async def main():
        message = await app.get_messages(111, 9)
        assert message.empty is True
        assert message.text is None

    asyncio.run(main())


# -- Message._parse: the replies=1 path shared by updates and sends ----------


def test_parse_resolves_the_reply_over_the_wire():
    app, native, _store = _client(
        {5: message_dict(5, "a reply", reply_to=3), 3: message_dict(3, "original")}
    )

    async def main():
        message = await Message._parse(app, message_dict(5, "a reply", reply_to=3))
        assert message.reply_to_message is not None
        assert message.reply_to_message.text == "original"
        # the fetch passes the replying message's own id
        assert _calls(native) == [_lookup(reply_to_message_ids=[5])]
        # the parsed message itself is cached for later lookups
        assert app.message_cache[(111, 5)] is message

    asyncio.run(main())


def test_parse_serves_the_reply_from_the_cache():
    app, native, _store = _client({})
    original = Message._from_dict(app, message_dict(3, "original"))
    app.message_cache[(111, 3)] = original

    async def main():
        message = await Message._parse(app, message_dict(5, "a reply", reply_to=3))
        assert message.reply_to_message is original
        assert _calls(native) == []  # no wire round trip

    asyncio.run(main())


def test_parse_leaves_the_reply_unset_when_it_vanished():
    app, _native, store = _client(
        {5: message_dict(5, "a reply", reply_to=3), 3: message_dict(3, "x")}
    )
    store.reply_error = errors.MessageIdsEmpty

    async def main():
        message = await Message._parse(app, message_dict(5, "a reply", reply_to=3))
        assert message.reply_to_message is None
        assert message.text == "a reply"  # the message itself is fine

    asyncio.run(main())


def test_parse_skips_service_messages_and_unbound_clients():
    app, native, _store = _client({3: message_dict(3, "original")})

    async def main():
        # service messages carry no reply fetch (Pyrogram parses them
        # without the reply block)
        message = await Message._parse(
            app, message_dict(5, None, reply_to=3, service="new_chat_title")
        )
        assert message.reply_to_message is None
        assert _calls(native) == []
        # without a client the parse is a plain _from_dict
        unbound = await Message._parse(None, message_dict(5, "a reply", reply_to=3))
        assert unbound.reply_to_message is None

    asyncio.run(main())
