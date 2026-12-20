"""Media details past Pyrogram 2.0.106: a video's cover, start timestamp and
qualities, live photos and live locations."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageMediaType
from oxigram.types import LivePhoto, Message, PaidMediaLivePhoto, Photo, VideoQuality

PHOTO = {"v": 1, "file_id": "P", "file_unique_id": "PU", "width": 1280, "height": 720}
VIDEO = {
    "v": 1,
    "file_id": "V",
    "file_unique_id": "VU",
    "mime_type": "video/mp4",
    "duration": 61,
    "width": 1280,
    "height": 720,
}


def message(cls=oxigram.Client, **fields):
    app = cls("t_media_extras", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update({"text": None, **fields})
    return app, Message._from_dict(app, data)


def test_video_cover_start_timestamp_and_qualities():
    video = dict(
        VIDEO,
        cover=PHOTO,
        start_timestamp=12,
        qualities=[
            {
                "v": 1,
                "file_id": "Q",
                "file_unique_id": "QU",
                "width": 640,
                "height": 360,
                "codec": "h265",
                "file_size": 1000,
            }
        ],
    )
    for cls in (oxigram.Client, pyrogram.Client):
        _, msg = message(cls, media="video", video=video, caption="clip")
        assert msg.media is MessageMediaType.VIDEO
        assert isinstance(msg.video.cover, Photo)
        assert msg.video.cover.width == 1280
        assert msg.video.start_timestamp == 12
        (quality,) = msg.video.qualities
        assert isinstance(quality, VideoQuality)
        assert (quality.width, quality.height, quality.codec) == (640, 360, "h265")
        assert msg.video.json()["qualities"][0]["file_size"] == 1000
        assert msg.caption == "clip"


def test_plain_video_has_no_extras():
    _, msg = message(media="video", video=VIDEO)
    assert msg.video.cover is None
    assert msg.video.start_timestamp is None
    assert msg.video.qualities is None


LIVE_PHOTO = {
    "v": 1,
    "photo": PHOTO,
    "file_id": "L",
    "file_unique_id": "LU",
    "width": 1080,
    "height": 1920,
    "duration": 3,
    "mime_type": "video/mp4",
    "file_size": 900,
}


def test_live_photo_media():
    app, msg = message(media="live_photo", live_photo=LIVE_PHOTO, photo=PHOTO, caption="hi")
    assert msg.media is MessageMediaType.LIVE_PHOTO
    assert isinstance(msg.live_photo, LivePhoto)
    assert msg.live_photo.photo.file_id == "P"
    assert (msg.live_photo.file_id, msg.live_photo.duration) == ("L", 3)
    # the still is the message's photo too, as in the Bot API
    assert msg.photo is not None and msg.photo.file_id == "P"
    assert msg.caption == "hi"
    assert asyncio.run(filters.live_photo(app, msg))
    assert asyncio.run(filters.photo(app, msg))
    assert asyncio.run(filters.media(app, msg))


def test_the_shims_see_a_live_photo_as_a_photo():
    app, msg = message(
        pyrogram.Client, media="live_photo", live_photo=LIVE_PHOTO, photo=PHOTO, caption="hi"
    )
    assert msg.media is MessageMediaType.PHOTO
    assert msg.photo.file_id == "P"
    assert msg.caption == "hi" and msg.text is None
    assert asyncio.run(pyrogram.filters.photo(app, msg))
    assert asyncio.run(pyrogram.filters.media(app, msg))


def test_external_reply_and_paid_live_photo():
    _, msg = message(
        text="re",
        external_reply={"media": "live_photo", "live_photo": LIVE_PHOTO, "photo": PHOTO},
    )
    assert msg.external_reply.media is MessageMediaType.LIVE_PHOTO
    assert msg.external_reply.live_photo.file_id == "L"
    assert msg.external_reply.photo.file_id == "P"
    _, msg = message(
        media="paid_media",
        paid_media={
            "star_count": 5,
            "paid_media": [{"type": "live_photo", "live_photo": LIVE_PHOTO}],
        },
    )
    (item,) = msg.paid_media.paid_media
    assert isinstance(item, PaidMediaLivePhoto)
    assert item.type == "live_photo"
    assert item.live_photo.photo.file_id == "P"


LIVE_LOCATION = {
    "v": 1,
    "longitude": -51.2,
    "latitude": -30.0,
    "horizontal_accuracy": 15,
    "live_period": 900,
    "heading": 90,
    "proximity_alert_radius": 100,
}


def test_live_location():
    app, msg = message(media="location", location=LIVE_LOCATION)
    assert msg.media is MessageMediaType.LOCATION
    location = msg.location
    assert (location.latitude, location.horizontal_accuracy) == (-30.0, 15)
    assert (location.live_period, location.heading, location.proximity_alert_radius) == (
        900,
        90,
        100,
    )
    assert location.json()["live_period"] == 900
    assert asyncio.run(filters.location(app, msg))


def test_static_location_has_no_live_fields():
    for cls in (oxigram.Client, pyrogram.Client):
        _, msg = message(
            cls, media="location", location={"v": 1, "longitude": 1.0, "latitude": 2.0}
        )
        assert msg.media is MessageMediaType.LOCATION
        assert msg.location.live_period is None
        assert msg.location.json() == {"longitude": 1.0, "latitude": 2.0}


def test_the_shims_see_no_live_location():
    # Pyrogram 2.0.106 had no type for messageMediaGeoLive
    app, msg = message(pyrogram.Client, media="location", location=LIVE_LOCATION)
    assert msg.media is None
    assert msg.location is None
    assert not asyncio.run(pyrogram.filters.location(app, msg))
    assert not asyncio.run(pyrogram.filters.media(app, msg))
