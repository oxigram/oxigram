"""Forwards, copies and videos past Pyrogram 2.0.106: effects and a video's
new start on forwards and copies, Client.copy_messages, and a video's cover
and start timestamp on send_video and InputMediaVideo."""

from __future__ import annotations

import oxigram
import pyrogram
from conftest import NativeRecorder, envelope
from oxigram import types
from oxigram.types import Message
from test_message_effects import EFFECT, run, send_options

SENT = envelope("ok", message_id=50)["message"]
VIDEO_ID = "BAACAgIAAxkBAAIBY2Y"


def _client(cls=oxigram.Client):
    app = cls("t_forward_copy_extras", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(
        {"send_media_group": [SENT], "forward_messages": [SENT, SENT]},
        default=SENT,
    )
    object.__setattr__(app, "_client", native)
    return app, native


def test_forwards_take_an_effect_and_a_video_start():
    app, native = _client()
    run(app.forward_messages(111, 222, 5, message_effect_id=EFFECT, video_start_timestamp=30))
    call = native.last("forward_messages")
    assert call["send_options"] == {"effect_id": EFFECT}
    assert call["video_start_timestamp"] == 30
    assert not call["drop_author"]


def test_pyrogram_style_forwards_send_what_they_did():
    app, native = _client(pyrogram.Client)
    run(app.forward_messages(111, 222, [5, 6], True))
    call = native.last("forward_messages")
    assert (call["send_options"], call["video_start_timestamp"]) == (None, None)
    assert (call["drop_author"], call["drop_media_captions"]) == (False, False)


def test_copy_messages_forwards_without_the_author():
    app, native = _client()
    copies = run(app.copy_messages(111, 222, [5, 6], remove_caption=True, message_thread_id=3))
    assert [m.id for m in copies] == [50, 50]
    call = native.last("forward_messages")
    assert call["message_ids"] == [5, 6]
    assert (call["drop_author"], call["drop_media_captions"]) == (True, True)
    assert call["message_thread_id"] == 3
    one = run(app.copy_messages(111, 222, 5, direct_messages_topic_id=42))
    assert isinstance(one, Message)
    call = native.last("forward_messages")
    assert (call["drop_author"], call["drop_media_captions"]) == (True, False)
    assert call["send_options"] == {"direct_messages_topic_id": 42}


def _video_message(app):
    data = envelope(
        None,
        message_id=9,
        media="video",
        caption="clip",
        video={"v": 1, "file_id": VIDEO_ID, "file_unique_id": "u", "duration": 3},
    )["message"]
    return Message._from_dict(app, data)


def test_copies_take_an_effect_and_a_video_start():
    app, native = _client()
    message = Message._from_dict(app, envelope("hi", message_id=7)["message"])
    run(message.copy(111, message_effect_id=EFFECT))
    assert send_options(native, "send_message") == {"effect_id": EFFECT}

    video = _video_message(app)
    run(video.copy(111))
    assert native.last("send_cached_media")["file_id"] == VIDEO_ID
    run(video.copy(111, video_start_timestamp=12))
    call = native.last("send_video")
    assert (call["video"], call["start_timestamp"], call["caption"]) == (VIDEO_ID, 12, "clip")


def test_videos_take_a_cover_and_a_start():
    app, native = _client()
    run(app.send_video(111, "v.mp4", cover="cover.jpg", start_timestamp=7))
    call = native.last("send_video")
    assert (call["cover"], call["start_timestamp"]) == ("cover.jpg", 7)
    run(app.send_video(111, "v.mp4"))
    call = native.last("send_video")
    assert (call["cover"], call["start_timestamp"]) == (None, None)


def test_album_videos_take_a_cover_and_a_start():
    app, native = _client()
    album = [
        types.InputMediaPhoto("p.jpg"),
        types.InputMediaVideo("v.mp4", cover=b"jpeg", start_timestamp=5),
    ]
    run(app.send_media_group(111, album))
    call = native.last("send_media_group")
    assert call["covers"] == [None, b"jpeg"]
    assert call["items"][1][2]["start_timestamp"] == 5
    assert "start_timestamp" not in call["items"][0][2]
    run(app.send_media_group(111, [types.InputMediaVideo("v.mp4")]))
    call = native.last("send_media_group")
    assert call["covers"] is None
    assert "start_timestamp" not in call["items"][0][2]


def test_edited_videos_take_a_cover_and_a_start():
    app, native = _client()
    media = types.InputMediaVideo("v.mp4", cover="c.jpg", start_timestamp=2)
    run(app.edit_message_media(111, 7, media))
    call = native.last("edit_message_media")
    assert call["cover"] == "c.jpg"
    assert call["media_meta"]["start_timestamp"] == 2
