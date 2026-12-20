"""Paid sends past Pyrogram 2.0.106: ``allow_paid_broadcast`` (a bot paying
to pass the broadcast limit) and ``paid_message_star_count`` (a user paying
to message a chat that charges for messages) on every sender, forwards and
copies."""

from __future__ import annotations

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.types import Message
from test_message_effects import SENDS, run, send_options

SENT = envelope("ok", message_id=50)["message"]
PAID = {"allow_paid_broadcast": True, "paid_message_star_count": 30}


def _client(cls=oxigram.Client):
    app = cls("t_paid_sends", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(
        {"send_media_group": [SENT], "forward_messages": [SENT], "get_messages": [SENT]},
        default=SENT,
    )
    object.__setattr__(app, "_client", native)
    return app, native


@pytest.mark.parametrize(("method", "send"), SENDS, ids=[name for name, _ in SENDS])
def test_every_sender_takes_the_paid_options(method, send):
    app, native = _client()
    run(send(app, allow_paid_broadcast=True, paid_message_star_count=30))
    assert send_options(native, method) == PAID
    run(send(app, allow_paid_broadcast=False, paid_message_star_count=0))
    assert send_options(native, method) is None


def test_forwards_take_the_paid_options():
    app, native = _client()
    run(app.forward_messages(111, 222, [1, 2], paid_message_star_count=20))
    assert native.last("forward_messages")["send_options"] == {"paid_message_star_count": 20}
    run(app.forward_messages(111, 222, 1, allow_paid_broadcast=True))
    assert native.last("forward_messages")["send_options"] == {"allow_paid_broadcast": True}


def test_copies_take_the_paid_options():
    app, native = _client()
    message = Message._from_dict(app, envelope("hi", message_id=7)["message"])
    run(message.copy(333, allow_paid_broadcast=True, paid_message_star_count=30))
    assert send_options(native, "send_message") == PAID
    location = envelope(
        None, message_id=8, media="location", location={"latitude": 1.0, "longitude": 2.0}
    )["message"]
    run(Message._from_dict(app, location).copy(333, paid_message_star_count=5))
    assert send_options(native, "send_location") == {"paid_message_star_count": 5}


def test_pyrogram_style_forwards_and_copies_send_what_they_did():
    app, native = _client(pyrogram.Client)
    run(app.forward_messages(111, 222, [1, 2], disable_notification=True))
    assert native.last("forward_messages")["send_options"] is None
    message = Message._from_dict(app, envelope("hi", message_id=7)["message"])
    run(message.copy(333, disable_notification=True))
    assert send_options(native, "send_message") == {"disable_notification": True}


def test_the_shims_clients_can_pay_too():
    app, native = _client(pyrogram.Client)
    run(app.send_message(111, "hi", paid_message_star_count=10))
    assert send_options(native, "send_message") == {"paid_message_star_count": 10}
