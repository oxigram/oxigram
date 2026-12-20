"""Media in polls, past Pyrogram 2.0.106: ``Poll.media``,
``Poll.explanation_media`` and ``PollOption.media`` (``PollMedia``), and
sending them with ``Client.send_poll``."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.enums import MessageMediaType
from oxigram.types import (
    InputMediaAudio,
    InputMediaLink,
    InputMediaLivePhoto,
    InputMediaLocation,
    InputMediaPhoto,
    InputMediaSticker,
    InputMediaVenue,
    InputPollOption,
    Link,
    Message,
    Poll,
    PollMedia,
)
from test_message_effects import run

PHOTO = {"file_id": "P", "file_unique_id": "U", "width": 2, "height": 2, "date": 1}
POLL = {
    "v": 1,
    "id": "77",
    "question": "Which?",
    "options": [
        {
            "text": "Here",
            "voter_count": 0,
            "data": "MA",
            "media": {"location": {"latitude": 1.5, "longitude": 2.5}},
        },
        {
            "text": "Site",
            "voter_count": 0,
            "data": "MQ",
            "media": {"link": {"url": "https://example.com"}},
        },
        {
            "text": "Sticker",
            "voter_count": 0,
            "data": "Mg",
            "media": {"sticker": {"file_id": "S", "file_unique_id": "SU", "emoji": "🙂"}},
        },
        {"text": "Plain", "voter_count": 0, "data": "Mw", "media": None},
    ],
    "total_voter_count": 0,
    "type": "quiz",
    "media": {"photo": PHOTO},
    "explanation": "Because",
    "explanation_media": {"video": {"file_id": "V", "file_unique_id": "VU", "duration": 3}},
}


def test_polls_carry_their_media():
    app = oxigram.Client("t_poll_media", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update({"text": None, "media": "poll", "poll": POLL})
    msg = Message._from_dict(app, data)
    assert msg.media is MessageMediaType.POLL
    poll = msg.poll
    assert isinstance(poll.media, PollMedia)
    assert poll.media.photo is not None and poll.media.photo.file_id == "P"
    assert poll.media.video is None
    assert poll.explanation_media.video.file_id == "V"
    location, link, sticker, plain = (option.media for option in poll.options)
    assert (location.location.latitude, location.location.longitude) == (1.5, 2.5)
    assert isinstance(link.link, Link)
    assert link.link.url == "https://example.com"
    assert sticker.sticker.emoji == "🙂"
    assert plain is None


def test_poll_media_in_json():
    poll = Poll._from_dict(POLL)
    out = poll.json()
    assert out["media"] == {"photo": poll.media.photo.json()}
    assert out["options"][1]["media"] == {"link": {"url": "https://example.com"}}
    assert "media" not in out["options"][3]
    assert Poll._from_dict({**POLL, "media": None, "explanation_media": None}).media is None


def _client():
    app = oxigram.Client("t_poll_media_send", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=envelope("ok", message_id=50)["message"])
    object.__setattr__(app, "_client", native)
    return app, native


def test_send_poll_with_media():
    app, native = _client()
    run(
        app.send_poll(
            111,
            "Where?",
            [
                InputPollOption("Here", media=InputMediaLocation(1.5, 2.5, 10)),
                InputPollOption("Site", media=InputMediaLink("https://example.com")),
                InputPollOption("Cat", media=InputMediaSticker(b"webp", emoji="🐱")),
                "Plain",
            ],
            media=InputMediaPhoto("AgACphoto.jpg"),
            explanation_media=InputMediaVenue(
                1.0, 2.0, "Cafe", "Main St", google_place_id="g1", google_place_type="cafe"
            ),
        )
    )
    call = native.last("send_poll").args
    assert call["options"] == ["Here", "Site", "Cat", "Plain"]
    extras = call["extras"]
    assert extras["media"] == {"kind": "file", "index": 1}
    assert extras["explanation_media"] == {
        "kind": "venue",
        "latitude": 1.0,
        "longitude": 2.0,
        "title": "Cafe",
        "address": "Main St",
        "provider": "gplaces",
        "venue_id": "g1",
        "venue_type": "cafe",
    }
    assert extras["option_media"] == [
        {"kind": "location", "latitude": 1.5, "longitude": 2.5, "horizontal_accuracy": 10},
        {"kind": "link", "url": "https://example.com"},
        {"kind": "file", "index": 0},
        None,
    ]
    sticker, photo = call["media"]
    assert sticker == (b"webp", None, {"kind": "sticker", "emoji": "🐱", "file_name": None})
    assert photo[2]["kind"] == "photo"
    assert call["live_videos"] is None


def test_send_poll_with_a_live_photo():
    app, native = _client()
    run(
        app.send_poll(
            111,
            "Which?",
            ["a", "b"],
            media=InputMediaLivePhoto(b"mp4", b"jpg"),
        )
    )
    call = native.last("send_poll").args
    assert call["extras"]["media"] == {"kind": "file", "index": 0}
    (item,) = call["media"]
    assert item[0] == b"jpg"
    assert call["live_videos"] == [b"mp4"]


def test_send_poll_refuses_media_a_slot_cant_hold():
    app, _ = _client()
    with pytest.raises(ValueError, match="a poll option"):
        run(app.send_poll(111, "Q", [InputPollOption("a", media=InputMediaAudio(b"x")), "b"]))
    with pytest.raises(ValueError, match="a poll"):
        run(app.send_poll(111, "Q", ["a", "b"], media=InputMediaLink("https://example.com")))
    with pytest.raises(ValueError, match="a quiz explanation"):
        run(app.send_poll(111, "Q", ["a", "b"], explanation_media=InputMediaSticker(b"x")))
