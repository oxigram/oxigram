"""Sending live photos past Pyrogram 2.0.106: ``Client.send_live_photo``,
``InputMediaLivePhoto`` in albums and media edits, and
``InputPaidMediaLivePhoto``."""

from __future__ import annotations

import io

import oxigram
from conftest import NativeRecorder, envelope
from oxigram.types import (
    InputMediaLivePhoto,
    InputMediaPhoto,
    InputPaidMediaLivePhoto,
    InputPaidMediaPhoto,
    Message,
)
from test_message_effects import run

SENT = envelope("ok", message_id=50)["message"]


def _client(default=SENT):
    app = oxigram.Client("t_live_photo_sends", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=default)
    object.__setattr__(app, "_client", native)
    return app, native


def test_send_live_photo_marshals_both_files():
    app, native = _client()
    video = io.BytesIO(b"mp4")
    video.name = "/tmp/clip.mp4"
    message = run(
        app.send_live_photo(
            111,
            "still.jpg",
            video,
            caption="**boom**",
            has_spoiler=True,
            show_caption_above_media=True,
            protect_content=True,
        )
    )
    assert isinstance(message, Message)
    assert native.last("send_live_photo").args == {
        "chat_id": 111,
        "photo": "still.jpg",
        "video": b"mp4",
        "photo_file_name": None,
        "video_file_name": "clip.mp4",
        "caption": "boom",
        "has_spoiler": True,
        "send_options": {"protect_content": True, "invert_media": True},
        "reply_markup": None,
        "entities": [{"type": "bold", "offset": 0, "length": 4}],
        "progress": None,
    }


def test_send_live_photo_plain():
    app, native = _client()
    run(app.send_live_photo(111, "photo-file-id", "video-file-id"))
    call = native.last("send_live_photo")
    assert (call["caption"], call["has_spoiler"], call["send_options"]) == ("", False, None)


def test_album_live_photos_ride_beside_their_still():
    app, native = _client(default=[SENT])
    run(
        app.send_media_group(
            111,
            [
                InputMediaLivePhoto("clip.mp4", "still.jpg", caption="a", has_spoiler=True),
                InputMediaPhoto("p.jpg"),
            ],
        )
    )
    call = native.last("send_media_group")
    (live, _, live_meta), (plain, _, plain_meta) = call["items"]
    assert (live, live_meta["kind"], live_meta["has_spoiler"]) == ("still.jpg", "live_photo", True)
    assert (plain, plain_meta["kind"]) == ("p.jpg", "photo")
    assert call["live_videos"] == ["clip.mp4", None]

    run(app.send_media_group(111, [InputMediaPhoto("p.jpg"), InputMediaPhoto("q.jpg")]))
    assert native.last("send_media_group")["live_videos"] is None


def test_edit_message_media_with_a_live_photo():
    app, native = _client()
    run(app.edit_message_media(111, 5, InputMediaLivePhoto("video-id", "photo-id", caption="x")))
    call = native.last("edit_message_media")
    assert (call["media"], call["media_meta"]["kind"], call["live_video"]) == (
        "photo-id",
        "live_photo",
        "video-id",
    )
    run(app.edit_message_media(111, 5, InputMediaPhoto("photo-id")))
    assert native.last("edit_message_media")["live_video"] is None


def test_paid_live_photos():
    app, native = _client()
    run(
        app.send_paid_media(
            111,
            10,
            [InputPaidMediaLivePhoto("clip.mp4", "still.jpg"), InputPaidMediaPhoto("p.jpg")],
        )
    )
    call = native.last("send_paid_media")
    assert [(media, meta["kind"]) for media, _, meta in call["items"]] == [
        ("still.jpg", "live_photo"),
        ("p.jpg", "photo"),
    ]
    assert call["live_videos"] == ["clip.mp4", None]
