"""Media in polls, past Pyrogram 2.0.106: `PollMedia`, attached to a poll,
its quiz explanation or one of its options, and `Link`, a link attached to
an option."""

from __future__ import annotations

from typing import Any

from .live_photo import LivePhoto
from .location import Location
from .media import Animation, Audio, Document, Sticker, Video
from .object import Object
from .photo import Photo
from .venue import Venue


class Link(Object):
    """An HTTP link attached to a poll option (``PollMedia.link``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        url (str): The link's URL.
    """

    def __init__(self, *, url: str) -> None:
        self.url = url


class PollMedia(Object):
    """Media attached to a poll (``Poll.media``), to a quiz's explanation
    (``Poll.explanation_media``) or to an option (``PollOption.media``).

    At most one attribute is set: the one of the media's kind. New in
    oxigram, past Pyrogram 2.0.106.

    Attributes:
        animation (Animation): An animation. ``None`` otherwise.
        audio (Audio): An audio file; not in poll options, for now. ``None``
            otherwise.
        document (Document): A general file; not in poll options, for now.
            ``None`` otherwise.
        link (Link): An HTTP link; in poll options only. ``None`` otherwise.
        live_photo (LivePhoto): A live photo. ``None`` otherwise.
        location (Location): A location. ``None`` otherwise.
        photo (Photo): A photo. ``None`` otherwise.
        sticker (Sticker): A sticker; in poll options only, for now. ``None``
            otherwise.
        venue (Venue): A venue. ``None`` otherwise.
        video (Video): A video. ``None`` otherwise.
    """

    def __init__(
        self,
        *,
        animation: Animation | None = None,
        audio: Audio | None = None,
        document: Document | None = None,
        link: Link | None = None,
        live_photo: LivePhoto | None = None,
        location: Location | None = None,
        photo: Photo | None = None,
        sticker: Sticker | None = None,
        venue: Venue | None = None,
        video: Video | None = None,
    ) -> None:
        self.animation = animation
        self.audio = audio
        self.document = document
        self.link = link
        self.live_photo = live_photo
        self.location = location
        self.photo = photo
        self.sticker = sticker
        self.venue = venue
        self.video = video

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> PollMedia | None:
        if not data:
            return None
        link = data.get("link")

        def document(kind: str, media_cls: Any) -> Any:
            value = data.get(kind)
            return media_cls(**value) if value else None

        return cls(
            animation=document("animation", Animation),
            audio=document("audio", Audio),
            document=document("document", Document),
            link=Link(url=link.get("url") or "") if link else None,
            live_photo=LivePhoto._from_dict(data.get("live_photo")),
            location=Location._from_dict(data.get("location")),
            photo=Photo._from_dict(data.get("photo")),
            sticker=document("sticker", Sticker),
            venue=Venue._from_dict(data.get("venue")),
            video=document("video", Video),
        )

    def json(self) -> dict[str, Any]:
        """This media as a plain dict.

        Returns:
            A dict with the one attribute that is set, as a dict.
        """
        out: dict[str, Any] = {}
        for key, value in vars(self).items():
            if key.startswith("_") or value is None:
                continue
            dump = getattr(value, "json", None)
            out[key] = (
                dump()
                if callable(dump)
                else {k: v for k, v in vars(value).items() if not k.startswith("_")}
            )
        return out
