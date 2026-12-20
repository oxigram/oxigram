"""Where a message came from and who sent it, past Pyrogram 2.0.106:
``Message.forward_origin`` next to the ``forward_*`` attributes Pyrogram had,
external replies, story replies and the newer sender details."""

from __future__ import annotations

import oxigram
import pyrogram
import pytest
from conftest import envelope
from oxigram.enums import ChatType, MessageMediaType, MessageOriginType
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


def reply(**fields):
    app = oxigram.Client("t_external", api_id=1, api_hash="h", workers=1)
    data = envelope("re")["message"]
    data.update(fields)
    return Message._from_dict(app, data)


def test_external_replies_describe_the_replied_to_message():
    message = reply(
        reply_to_message_id=30,
        external_reply={
            "origin": {"type": "channel", "date": 50, "chat": CHANNEL, "message_id": 30},
            "chat": CHANNEL,
            "message_id": 30,
            "media": "dice",
            "dice": {"emoji": "🎲", "value": 4},
        },
    )
    external = message.external_reply
    assert external is not None
    assert isinstance(external.origin, MessageOriginChannel)
    assert (external.chat.id, external.message_id) == (-1009, 30)
    assert external.media is MessageMediaType.DICE
    assert external.dice.value == 4
    assert external.photo is None
    assert message.reply_to_story is None


def test_story_replies():
    message = reply(reply_to_story={"v": 1, "id": 3, "chat": {"v": 1, "id": 7, "type": "private"}})
    assert message.reply_to_story is not None
    assert (message.reply_to_story.id, message.reply_to_story.chat.id) == (3, 7)
    assert message.external_reply is None


def test_sender_details():
    message = reply(
        sender_boost_count=3,
        sender_tag="mod",
        sender_business_bot={"v": 1, "id": 77, "is_bot": True},
        is_from_offline=True,
        paid_star_count=10,
        is_paid_post=True,
    )
    assert (message.sender_boost_count, message.sender_tag) == (3, "mod")
    assert message.sender_business_bot.id == 77
    assert message.is_from_offline and message.is_paid_post
    assert message.paid_star_count == 10
    plain = reply()
    assert plain.sender_boost_count is None and plain.sender_business_bot is None
    assert plain.is_from_offline is False
