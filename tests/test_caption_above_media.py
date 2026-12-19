"""Captions above the media past Pyrogram 2.0.106:
``show_caption_above_media`` on the media senders, the ``InputMedia``
descriptors and the caption edits, and on received messages."""

from __future__ import annotations

import asyncio
import inspect
import json

import oxigram
from conftest import NativeRecorder, envelope
from oxigram import types
from oxigram.types import Message

SENT = json.dumps(envelope("ok", message_id=50)["message"])


def run(value):
    """Await a coroutine; outside a loop the call already ran synchronously."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client():
    app = oxigram.Client("t_caption_above", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(
        {
            "send_media_group": json.dumps([json.loads(SENT)]),
            "edit_inline_message": True,
        },
        default=SENT,
    )
    object.__setattr__(app, "_client", native)
    return app, native


def send_options(native, method):
    payload = native.last(method)["send_options"]
    return json.loads(payload) if payload is not None else None


def test_media_senders_put_the_caption_above():
    app, native = _client()
    run(app.send_photo(111, "p.jpg", "cap", show_caption_above_media=True))
    assert send_options(native, "send_photo") == {"invert_media": True}
    run(app.send_video(111, "v.mp4", show_caption_above_media=True))
    assert send_options(native, "send_video") == {"invert_media": True}
    run(app.send_animation(111, "a.gif", show_caption_above_media=True))
    assert send_options(native, "send_animation") == {"invert_media": True}
    run(app.send_cached_media(111, "AgADBAAD", show_caption_above_media=True))
    assert send_options(native, "send_cached_media") == {"invert_media": True}
    run(app.send_photo(111, "p.jpg", "cap"))
    assert send_options(native, "send_photo") is None


def test_an_album_puts_its_caption_above_when_a_member_asks():
    app, native = _client()
    album = [
        types.InputMediaPhoto("a.jpg"),
        types.InputMediaVideo("b.mp4", caption="cap", show_caption_above_media=True),
    ]
    run(app.send_media_group(111, album))
    assert send_options(native, "send_media_group") == {"invert_media": True}
    run(app.send_media_group(111, [types.InputMediaPhoto("a.jpg")]))
    assert send_options(native, "send_media_group") is None


def test_descriptors_take_it_keyword_only():
    photo = types.InputMediaPhoto("a.jpg", "cap", None, None, True)
    assert (photo.has_spoiler, photo.show_caption_above_media) == (True, None)
    assert photo._to_native_meta()["show_caption_above_media"] is False
    animation = types.InputMediaAnimation("a.gif", show_caption_above_media=True)
    assert animation._to_native_meta()["show_caption_above_media"] is True


def test_caption_edits_put_the_caption_above():
    app, native = _client()
    run(app.edit_message_caption(111, 5, "cap", show_caption_above_media=True))
    assert native.last("edit_message_text")["invert_media"] is True
    run(app.edit_message_caption(111, 5, "cap"))
    assert native.last("edit_message_text")["invert_media"] is False

    run(
        app.edit_message_media(
            111, 5, types.InputMediaPhoto("p.jpg", show_caption_above_media=True)
        )
    )
    meta = json.loads(native.last("edit_message_media")["media_json"])
    assert meta["show_caption_above_media"] is True

    run(app.edit_inline_caption("AQAAAA", "cap", show_caption_above_media=True))
    assert native.last("edit_inline_message")["invert_media"] is True

    message = Message._from_dict(app, envelope("x", message_id=5)["message"])
    run(message.edit_caption("cap", show_caption_above_media=True))
    assert native.last("edit_message_text")["invert_media"] is True


def test_received_messages_say_where_the_caption_goes():
    data = envelope("x")["message"]
    data["show_caption_above_media"] = True
    assert Message._from_dict(None, data).show_caption_above_media is True
    assert Message._from_dict(None, envelope("x")["message"]).show_caption_above_media is False
