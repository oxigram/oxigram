"""Message effects past Pyrogram 2.0.106: ``message_effect_id`` on every
sender and ``Message.effect_id`` on received messages."""

from __future__ import annotations

import asyncio
import inspect

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder, envelope
from oxigram import types
from oxigram.types import Message

SENT = envelope("ok", message_id=50)["message"]
EFFECT = 5104841245755180586


def run(value):
    """Await a coroutine; outside a loop the call already ran synchronously."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client(cls=oxigram.Client):
    app = cls("t_effects", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"send_media_group": [SENT]}, default=SENT)
    object.__setattr__(app, "_client", native)
    return app, native


def send_options(native, method):
    return native.last(method)["send_options"]


SENDS = [
    ("send_message", lambda app, **kw: app.send_message(111, "hi", **kw)),
    ("send_photo", lambda app, **kw: app.send_photo(111, "p.jpg", **kw)),
    ("send_document", lambda app, **kw: app.send_document(111, "d.txt", **kw)),
    ("send_video", lambda app, **kw: app.send_video(111, "v.mp4", **kw)),
    ("send_audio", lambda app, **kw: app.send_audio(111, "a.mp3", **kw)),
    ("send_voice", lambda app, **kw: app.send_voice(111, "v.ogg", **kw)),
    ("send_animation", lambda app, **kw: app.send_animation(111, "a.gif", **kw)),
    ("send_sticker", lambda app, **kw: app.send_sticker(111, "s.webp", **kw)),
    ("send_video_note", lambda app, **kw: app.send_video_note(111, b"round", **kw)),
    ("send_location", lambda app, **kw: app.send_location(111, 1.0, 2.0, **kw)),
    ("send_venue", lambda app, **kw: app.send_venue(111, 1.0, 2.0, "T", "A", **kw)),
    ("send_contact", lambda app, **kw: app.send_contact(111, "+1", "N", **kw)),
    ("send_dice", lambda app, **kw: app.send_dice(111, **kw)),
    ("send_game", lambda app, **kw: app.send_game(111, "game", **kw)),
    (
        "send_paid_media",
        lambda app, **kw: app.send_paid_media(111, 5, [types.InputPaidMediaPhoto("p.jpg")], **kw),
    ),
    (
        "send_invoice",
        lambda app, **kw: app.send_invoice(
            111, "T", "D", "p", "XTR", [types.LabeledPrice("Item", 5)], **kw
        ),
    ),
    ("send_poll", lambda app, **kw: app.send_poll(111, "Q?", ["a", "b"], **kw)),
    (
        "send_media_group",
        lambda app, **kw: app.send_media_group(111, [types.InputMediaPhoto("p.jpg")], **kw),
    ),
]


@pytest.mark.parametrize(("method", "send"), SENDS, ids=[name for name, _ in SENDS])
def test_every_sender_takes_an_effect(method, send):
    app, native = _client()
    run(send(app, message_effect_id=EFFECT))
    assert send_options(native, method) == {"effect_id": EFFECT}
    run(send(app))
    assert send_options(native, method) is None


def test_the_effect_travels_with_the_reply():
    app, native = _client()
    run(app.send_message(111, "hi", reply_to_message_id=3, message_effect_id=EFFECT))
    assert send_options(native, "send_message") == {
        "reply_to": {"message_id": 3, "message_thread_id": None},
        "effect_id": EFFECT,
    }


def test_bound_replies_pass_the_effect_on():
    app, native = _client()
    message = Message._from_dict(app, envelope("hi")["message"])
    run(message.reply_text("hey", message_effect_id=EFFECT))
    assert send_options(native, "send_message") == {"effect_id": EFFECT}
    run(message.reply_poll("Q?", ["a", "b"], message_effect_id=EFFECT))
    assert send_options(native, "send_poll") == {"effect_id": EFFECT}
    run(message.reply_photo("p.jpg", message_effect_id=EFFECT))
    assert send_options(native, "send_photo") == {"effect_id": EFFECT}


def test_received_messages_carry_their_effect():
    data = envelope("boom")["message"]
    data["effect_id"] = EFFECT
    assert Message._from_dict(None, data).effect_id == EFFECT
    assert Message._from_dict(None, envelope("plain")["message"]).effect_id is None


def test_the_shims_clients_can_send_effects_too():
    # a new keyword-only argument: code written for Pyrogram never passes it
    app, native = _client(pyrogram.Client)
    run(app.send_message(111, "hi", message_effect_id=EFFECT))
    assert send_options(native, "send_message") == {"effect_id": EFFECT}
