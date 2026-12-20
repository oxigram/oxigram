"""Media in polls, past Pyrogram 2.0.106: ``Poll.media``,
``Poll.explanation_media`` and ``PollOption.media`` (``PollMedia``), and
sending them with ``Client.send_poll``."""

from __future__ import annotations

import oxigram
from conftest import envelope
from oxigram.enums import MessageMediaType
from oxigram.types import Link, Message, Poll, PollMedia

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
