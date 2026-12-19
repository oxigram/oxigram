"""Document-family media without Telegram: message parsing, filters and
serialization (the wire itself is ``test_live_telegram.py``)."""

from __future__ import annotations

from conftest import envelope
from oxigram.enums import MessageEntityType, MessageMediaType
from oxigram.types import (
    Animation,
    Audio,
    Document,
    Message,
    Sticker,
    Video,
    VideoNote,
    Voice,
)

VIDEO_FILE_ID = "BAACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpceBA"


def media_envelope(kind: str, media_object: dict, **overrides) -> dict:
    """A schema envelope with one media kind filled, the way the core
    classifies document messages."""
    update = envelope("a caption", **overrides)
    message = update["message"]
    message["text"] = None
    message["caption"] = "a caption"
    message["media"] = kind
    for other in ("video", "audio", "voice", "animation", "document", "sticker", "video_note"):
        message[other] = None
    message[kind] = media_object
    message["has_media_spoiler"] = bool(overrides.pop("has_media_spoiler", False))
    return update


def test_video_message_parses():
    update = media_envelope(
        "video",
        {
            "file_id": VIDEO_FILE_ID,
            "file_unique_id": "AgADlTxGpdiU6Ug",
            "file_name": "clip.mp4",
            "mime_type": "video/mp4",
            "file_size": 4200,
            "date": 60,
            "duration": 61,
            "width": 1280,
            "height": 720,
            "supports_streaming": True,
            "thumbs": None,
        },
        entities=[{"type": "bold", "offset": 0, "length": 1}],
    )
    message = Message._from_dict(None, update["message"])
    assert message.media == MessageMediaType.VIDEO
    assert isinstance(message.video, Video)
    assert message.video.file_id == VIDEO_FILE_ID
    assert message.video.duration == 61
    assert (message.video.width, message.video.height) == (1280, 720)
    assert message.video.supports_streaming is True
    assert message.caption == "a caption"
    assert message.text is None
    # a captioned message's entities belong to the caption
    assert [e.type for e in message.caption_entities] == [MessageEntityType.BOLD]
    assert message.entities is None


def test_animation_wins_over_video_attributes():
    # a GIF: Animated + Video attributes — the animation field carries it
    update = media_envelope(
        "animation",
        {"file_id": VIDEO_FILE_ID, "duration": 4, "width": 400, "height": 400},
    )
    message = Message._from_dict(None, update["message"])
    assert message.media == MessageMediaType.ANIMATION
    assert isinstance(message.animation, Animation)
    assert message.animation.duration == 4
    assert message.video is None


def test_audio_and_voice_split_by_the_voice_flag():
    audio = media_envelope("audio", {"duration": 213, "performer": "Artist", "title": "Track"})
    message = Message._from_dict(None, audio["message"])
    assert message.media == MessageMediaType.AUDIO
    assert isinstance(message.audio, Audio)
    assert message.audio.performer == "Artist"

    voice = media_envelope("voice", {"duration": 7, "waveform": "AQIDBA"})
    message = Message._from_dict(None, voice["message"])
    assert message.media == MessageMediaType.VOICE
    assert isinstance(message.voice, Voice)
    assert message.voice.duration == 7
    assert message.voice.waveform == b"\x01\x02\x03\x04"
    assert message.voice.file_name is None


def test_document_sticker_and_video_note():
    document = media_envelope("document", {"file_name": "report.pdf", "file_size": 9})
    message = Message._from_dict(None, document["message"])
    assert message.media == MessageMediaType.DOCUMENT
    assert isinstance(message.document, Document)
    assert message.document.file_name == "report.pdf"

    sticker = media_envelope(
        "sticker", {"emoji": "🙂", "is_animated": True, "width": 512, "height": 512}
    )
    message = Message._from_dict(None, sticker["message"])
    assert message.media == MessageMediaType.STICKER
    assert isinstance(message.sticker, Sticker)
    assert message.sticker.emoji == "🙂"
    assert message.sticker.is_animated is True

    note = media_envelope("video_note", {"duration": 30, "length": 360})
    message = Message._from_dict(None, note["message"])
    assert message.media == MessageMediaType.VIDEO_NOTE
    assert isinstance(message.video_note, VideoNote)
    assert message.video_note.length == 360


def test_media_spoiler_flag_flows():
    update = media_envelope("video", {"duration": 1}, has_media_spoiler=True)
    message = Message._from_dict(None, update["message"])
    assert message.has_media_spoiler is True
    assert Message._from_dict(None, envelope("plain")["message"]).has_media_spoiler is False


def test_entities_route_to_caption_entities_on_media():
    update = media_envelope("document", {"file_name": "x"})
    update["message"]["entities"] = [
        {"type": "bold", "offset": 0, "length": 1},
        {"type": "text_link", "offset": 2, "length": 6, "url": "https://e.com"},
    ]
    message = Message._from_dict(None, update["message"])
    assert message.caption_entities is not None
    assert message.caption_entities[0].type == "bold"
    assert message.caption_entities[1].url == "https://e.com"
    assert message.entities is None

    # plain messages keep them as text entities
    update = envelope("hi there")
    update["message"]["entities"] = [{"type": "italic", "offset": 0, "length": 2}]
    message = Message._from_dict(None, update["message"])
    assert message.entities[0].type == "italic"
    assert message.caption_entities is None


def test_media_kind_json_round_trip():
    update = media_envelope("video", {"duration": 61, "width": 1280, "height": 720})
    message = Message._from_dict(None, update["message"])
    data = message.json()
    assert data["media"] == MessageMediaType.VIDEO
    assert data["video"]["duration"] == 61


# -- media filters ---------------------------------------------------------------


def test_media_kind_filters():
    from oxigram import filters

    video = Message._from_dict(None, media_envelope("video", {"duration": 1})["message"])
    text = Message._from_dict(None, envelope("plain text")["message"])

    import asyncio

    assert asyncio.run(filters.video(None, video))
    assert not asyncio.run(filters.video(None, text))
    assert not asyncio.run(filters.document(None, video))
    assert asyncio.run(filters.media(None, video))
    assert not asyncio.run(filters.media(None, text))
