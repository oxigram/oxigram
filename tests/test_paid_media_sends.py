"""Sending paid media past Pyrogram 2.0.106: ``Client.send_paid_media``
with ``InputPaidMediaPhoto`` and ``InputPaidMediaVideo``."""

from __future__ import annotations

import io

import oxigram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.types import InputMediaPhoto, InputPaidMediaPhoto, InputPaidMediaVideo, Message
from test_message_effects import run

SENT = envelope("ok", message_id=50)["message"]


def _client():
    app = oxigram.Client("t_paid_media_sends", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=SENT)
    object.__setattr__(app, "_client", native)
    return app, native


def test_send_paid_media_marshals_every_item():
    app, native = _client()
    upload = io.BytesIO(b"jpeg")
    upload.name = "/tmp/pic.jpg"
    message = run(
        app.send_paid_media(
            111,
            25,
            [
                InputPaidMediaPhoto(upload),
                InputPaidMediaVideo(
                    "v.mp4",
                    thumbnail=b"thumb",
                    cover="cover.jpg",
                    start_timestamp=3,
                    width=640,
                    height=360,
                    duration=9,
                    supports_streaming=False,
                ),
            ],
            caption="**look**",
            show_caption_above_media=True,
            payload="pm-1",
        )
    )
    assert isinstance(message, Message)
    call = native.last("send_paid_media")
    assert call.args == {
        "chat_id": 111,
        "star_count": 25,
        "items": [
            (b"jpeg", None, {"kind": "photo", "file_name": "pic.jpg"}),
            (
                "v.mp4",
                b"thumb",
                {
                    "kind": "video",
                    "width": 640,
                    "height": 360,
                    "duration": 9,
                    "supports_streaming": False,
                    "start_timestamp": 3,
                    "file_name": None,
                },
            ),
        ],
        "caption": "look",
        "entities": [{"type": "bold", "offset": 0, "length": 4}],
        "payload": "pm-1",
        "send_options": {"invert_media": True},
        "reply_markup": None,
        "covers": [None, "cover.jpg"],
        "live_videos": None,
    }


def test_send_paid_media_plain():
    app, native = _client()
    run(app.send_paid_media(111, 1, [InputPaidMediaPhoto("p.jpg")]))
    call = native.last("send_paid_media")
    assert (call["caption"], call["entities"], call["payload"], call["covers"]) == (
        "",
        None,
        None,
        None,
    )


def test_send_paid_media_refuses_other_items():
    app, _ = _client()
    with pytest.raises(ValueError, match="InputMediaPhoto is not a supported type"):
        run(app.send_paid_media(111, 1, [InputMediaPhoto("p.jpg")]))  # type: ignore[list-item]
