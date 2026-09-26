from __future__ import annotations

import asyncio

from oxigram.enums import ChatType, ParseMode
from oxigram.types import Chat, Message


def test_message_from_dict_text():
    m = Message._from_dict(
        None,
        {
            "v": 1,
            "id": 42,
            "text": "hello",
            "caption": None,
            "date": 1750000000,
            "outgoing": False,
            "service": False,
            "chat": {
                "v": 1,
                "id": 111,
                "type": "private",
                "title": None,
                "username": "alice",
                "first_name": "Alice",
                "last_name": None,
            },
            "from_user": {
                "v": 1,
                "id": 111,
                "is_bot": False,
                "is_self": False,
                "first_name": "Alice",
                "last_name": None,
                "username": "alice",
            },
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": False,
        },
    )
    assert m.id == 42
    assert m.text == "hello"
    assert m.caption is None
    assert m.media is None
    assert m.incoming is True
    assert m.outgoing is False
    assert m.chat.type == ChatType.PRIVATE
    assert m.from_user.username == "alice"
    assert m.from_user.name == "Alice"
    assert m.date is not None


def test_message_caption_routing():
    m = Message._from_dict(
        None,
        {
            "id": 1,
            "text": "look at this",
            "caption": None,
            "date": 0,
            "outgoing": False,
            "service": False,
            "chat": None,
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": True,
        },
    )
    assert m.text is None
    assert m.caption == "look at this"
    assert bool(m.media) is True


def test_service_message():
    m = Message._from_dict(
        None,
        {
            "id": 1,
            "text": None,
            "caption": None,
            "date": 0,
            "outgoing": False,
            "service": True,
            "chat": None,
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": False,
        },
    )
    assert m.service is True
    assert m.text is None


def test_chat_types():
    assert Chat._from_dict({"id": 1, "type": "bot"}).type == ChatType.BOT
    assert Chat._from_dict({"id": -1, "type": "group"}).type == ChatType.GROUP
    assert Chat._from_dict({"id": -100, "type": "supergroup"}).type == ChatType.SUPERGROUP
    assert Chat._from_dict({"id": -100, "type": "channel"}).type == ChatType.CHANNEL
    assert ChatType.PRIVATE == "private"
    assert ParseMode.MARKDOWN == "markdown"


def test_message_equality():
    a = Message._from_dict(
        None,
        {
            "id": 1,
            "text": "x",
            "date": 0,
            "outgoing": False,
            "chat": {"id": 111, "type": "private"},
        },
    )
    b = Message._from_dict(
        None,
        {
            "id": 1,
            "text": "y",
            "date": 0,
            "outgoing": False,
            "chat": {"id": 111, "type": "private"},
        },
    )
    c = Message._from_dict(
        None,
        {
            "id": 2,
            "text": "x",
            "date": 0,
            "outgoing": False,
            "chat": {"id": 111, "type": "private"},
        },
    )
    assert a == b
    assert a != c


class RecordingClient:
    def __init__(self):
        self.calls = []

    async def send_message(self, chat_id, text, **kwargs):
        self.calls.append({"chat_id": chat_id, "text": text, **kwargs})
        return None

    async def delete_messages(self, chat_id, message_ids, revoke=True):
        self.calls.append({"chat_id": chat_id, "message_ids": message_ids})
        return True


def _msg(client, chat_type="private"):
    return Message._from_dict(
        client,
        {
            "id": 7,
            "text": "hi",
            "caption": None,
            "date": 0,
            "outgoing": False,
            "service": False,
            "chat": {
                "v": 1,
                "id": 111,
                "type": chat_type,
                "title": "Group" if chat_type != "private" else None,
                "username": None,
                "first_name": "Alice" if chat_type == "private" else None,
                "last_name": None,
            },
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": False,
        },
    )


def test_reply_text_quote_defaults():
    client = RecordingClient()

    # private chat: quote defaults to False
    asyncio.run(_msg(client).reply_text("pong"))
    assert client.calls[-1]["reply_to_message_id"] is None

    # group: quote defaults to True
    asyncio.run(_msg(client, "supergroup").reply_text("pong"))
    assert client.calls[-1]["reply_to_message_id"] == 7

    # explicit quote overrides
    asyncio.run(_msg(client).reply_text("pong", quote=True))
    assert client.calls[-1]["reply_to_message_id"] == 7
    asyncio.run(_msg(client, "supergroup").reply_text("pong", quote=False))
    assert client.calls[-1]["reply_to_message_id"] is None


def test_reply_is_alias_of_reply_text():
    assert Message.reply is Message.reply_text


def test_delete_bound_method():
    client = RecordingClient()
    asyncio.run(_msg(client).delete())
    assert client.calls[-1]["message_ids"] == [7]
