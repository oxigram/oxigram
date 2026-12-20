"""Media details past Pyrogram 2.0.106: a video's cover, start timestamp and
qualities."""

from __future__ import annotations

import oxigram
import pyrogram
from conftest import envelope
from oxigram.enums import MessageMediaType
from oxigram.types import Message, Photo, VideoQuality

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
    data.update(text=None, **fields)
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
