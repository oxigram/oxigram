"""Where a message came from, past Pyrogram 2.0.106: ``Message.forward_origin``
next to the ``forward_*`` attributes Pyrogram had."""

from __future__ import annotations

import oxigram
import pyrogram
import pytest
from conftest import envelope
from oxigram.enums import ChatType, MessageOriginType
from oxigram.types import (
    Message,
    MessageOriginChannel,
    MessageOriginChat,
    MessageOriginHiddenUser,
    MessageOriginUser,
)

CHANNEL = {"v": 1, "id": -1009, "type": "channel", "title": "News"}


def forwarded(origin, cls=oxigram.Client):
    app = cls("t_origin", api_id=1, api_hash="h", workers=1)
    data = envelope("fwd")["message"]
    data.update(forward_date=50, forward_origin=origin)
    return Message._from_dict(app, data)


def test_user_origin():
    message = forwarded({"type": "user", "date": 50, "sender_user": {"v": 1, "id": 7}})
    origin = message.forward_origin
    assert isinstance(origin, MessageOriginUser)
    assert origin.type is MessageOriginType.USER
    assert origin.sender_user.id == 7
    assert origin.date == message.forward_date


def test_hidden_user_origin():
    origin = forwarded({"type": "hidden_user", "date": 50, "sender_user_name": "Ann"})
    assert isinstance(origin.forward_origin, MessageOriginHiddenUser)
    assert origin.forward_origin.sender_user_name == "Ann"


@pytest.mark.parametrize("cls", [oxigram.Client, pyrogram.Client])
def test_channel_origin(cls):
    origin = forwarded(
        {
            "type": "channel",
            "date": 50,
            "chat": CHANNEL,
            "message_id": 11,
            "author_signature": "ed",
        },
        cls,
    ).forward_origin
    assert isinstance(origin, MessageOriginChannel)
    assert (origin.chat.id, origin.chat.type) == (-1009, ChatType.CHANNEL)
    assert (origin.message_id, origin.author_signature) == (11, "ed")


def test_chat_origin():
    group = dict(CHANNEL, type="supergroup")
    origin = forwarded({"type": "chat", "date": 50, "sender_chat": group}).forward_origin
    assert isinstance(origin, MessageOriginChat)
    assert origin.sender_chat.type is ChatType.SUPERGROUP
    assert origin.author_signature is None


def test_messages_that_are_no_forwards_have_no_origin():
    assert forwarded(None).forward_origin is None
