"""Sending to channel direct messages past Pyrogram 2.0.106:
``direct_messages_topic_id`` and ``suggested_post_parameters`` on the
senders, forwards and copies, replies that stay in their topic, and
approving or declining suggested posts."""

from __future__ import annotations

from datetime import datetime

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.types import Message, SuggestedPostParameters, SuggestedPostPrice
from oxigram.utils import datetime_to_timestamp
from test_message_effects import SENDS, run, send_options

SENT = envelope("ok", message_id=50)["message"]
WHEN = datetime(2030, 1, 2, 3, 4, 5)
TERMS = SuggestedPostParameters(
    price=SuggestedPostPrice(currency="XTR", amount=100), send_date=WHEN
)
WIRE_TERMS = {
    "price": {"currency": "XTR", "amount": 100},
    "send_date": datetime_to_timestamp(WHEN),
}
NO_SUGGESTIONS = {"send_poll", "send_game", "send_media_group"}


def _client(cls=oxigram.Client):
    app = cls("t_suggested_post_sends", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(
        {"send_media_group": [SENT], "forward_messages": [SENT]},
        default=SENT,
    )
    object.__setattr__(app, "_client", native)
    return app, native


@pytest.mark.parametrize(("method", "send"), SENDS, ids=[name for name, _ in SENDS])
def test_every_sender_sends_to_a_direct_messages_topic(method, send):
    app, native = _client()
    run(send(app, direct_messages_topic_id=42))
    assert send_options(native, method) == {"direct_messages_topic_id": 42}
    if method not in NO_SUGGESTIONS:
        run(send(app, direct_messages_topic_id=42, suggested_post_parameters=TERMS))
        assert send_options(native, method) == {
            "direct_messages_topic_id": 42,
            "suggested_post": WIRE_TERMS,
        }


def test_a_free_post_with_no_date():
    app, native = _client()
    run(app.send_message(-1001, "post", suggested_post_parameters=SuggestedPostParameters()))
    assert send_options(native, "send_message") == {
        "suggested_post": {"price": None, "send_date": None}
    }


def test_forwards_and_copies_go_to_the_topic():
    app, native = _client()
    run(app.forward_messages(-1001, 222, 5, direct_messages_topic_id=42))
    assert native.last("forward_messages")["send_options"] == {"direct_messages_topic_id": 42}
    run(app.forward_messages(-1001, 222, 5, suggested_post_parameters=TERMS))
    assert native.last("forward_messages")["send_options"] == {"suggested_post": WIRE_TERMS}
    message = Message._from_dict(app, envelope("hi", message_id=7)["message"])
    run(message.copy(-1001, direct_messages_topic_id=42, suggested_post_parameters=TERMS))
    assert send_options(native, "send_message") == {
        "direct_messages_topic_id": 42,
        "suggested_post": WIRE_TERMS,
    }


def test_a_copied_poll_is_never_suggested():
    app, native = _client()
    poll = envelope(
        None,
        message_id=8,
        media="poll",
        poll={"v": 1, "id": "1", "question": "Q?", "options": [{"text": "a"}, {"text": "b"}]},
    )["message"]
    run(Message._from_dict(app, poll).copy(-1001, suggested_post_parameters=TERMS))
    assert send_options(native, "send_poll") is None


def _topic_message(app):
    data = envelope(
        "hi",
        chat_id=-1001,
        chat_type="channel",
        message_id=7,
        direct_messages_topic={"topic_id": 42, "user": {"v": 1, "id": 42, "first_name": "Ann"}},
    )["message"]
    return Message._from_dict(app, data)


def test_replies_stay_in_their_direct_messages_topic():
    app, native = _client()
    message = _topic_message(app)
    run(message.reply_text("hey", quote=False))
    assert send_options(native, "send_message") == {"direct_messages_topic_id": 42}
    run(message.reply_photo("p.jpg"))
    assert send_options(native, "send_photo") == {
        "reply_to": {"message_id": 7, "message_thread_id": None},
        "direct_messages_topic_id": 42,
    }
    run(message.reply_text("elsewhere", quote=False, direct_messages_topic_id=43))
    assert send_options(native, "send_message") == {"direct_messages_topic_id": 43}


def test_the_shims_replies_keep_pyrogram_behavior():
    app, native = _client(pyrogram.Client)
    run(_topic_message(app).reply_text("hey", quote=False))
    assert send_options(native, "send_message") is None


def test_approve_and_decline_suggested_posts():
    app, native = _client()
    assert run(app.approve_suggested_post(-1001, 7)) is True
    assert native.last("approve_suggested_post").args == {
        "chat_id": -1001,
        "message_id": 7,
        "send_date": None,
    }
    run(app.approve_suggested_post(-1001, 7, send_date=WHEN))
    assert native.last("approve_suggested_post")["send_date"] == datetime_to_timestamp(WHEN)
    assert run(app.decline_suggested_post(-1001, 7, comment="no")) is True
    assert native.last("decline_suggested_post").args == {
        "chat_id": -1001,
        "message_id": 7,
        "comment": "no",
    }
