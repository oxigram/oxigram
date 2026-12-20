"""Document message media.

Pyrogram's document-derived types — every one of them is a Telegram
"document" on the wire, distinguished only by its attributes. The file ids
are packed in the Bot API / TDLib format by the native core, so they can be
passed straight back to the ``send_*`` methods (and are interchangeable with
Bot API document file ids).
"""

from __future__ import annotations

import base64
from datetime import datetime
from typing import TYPE_CHECKING, Any, ClassVar

from ..utils import datetime_to_timestamp
from .object import Object
from .photo import Thumbnail

if TYPE_CHECKING:
    from ..client import Client


class _DocumentMedia(Object):
    """The identity fields every document kind carries."""

    def __init__(
        self,
        *,
        file_id: str | None = None,
        file_unique_id: str | None = None,
        file_name: str | None = None,
        mime_type: str | None = None,
        file_size: int | None = None,
        date: int | None = None,
        thumbs: list[dict[str, Any]] | None = None,
        **_extra: Any,
    ) -> None:
        self.file_id = file_id
        self.file_unique_id = file_unique_id
        self.file_name = file_name
        self.mime_type = mime_type
        self.file_size = file_size
        self.date = datetime.fromtimestamp(date) if date else None
        self.thumbs: list[Thumbnail] | None = (
            [Thumbnail(**thumb) for thumb in thumbs] if thumbs else None
        )

    def json(self) -> dict[str, Any]:
        return {
            "file_id": self.file_id,
            "file_unique_id": self.file_unique_id,
            "file_name": self.file_name,
            "mime_type": self.mime_type,
            "file_size": self.file_size,
            "date": datetime_to_timestamp(self.date),
            "thumbs": [thumb.json() for thumb in self.thumbs] if self.thumbs else None,
        }

    def __repr__(self) -> str:
        return f"{type(self).__name__}(file_id={self.file_id!r}, file_size={self.file_size!r})"


class Video(_DocumentMedia):
    """A video (``DocumentAttributeVideo``, not round, not animated)."""

    def __init__(
        self, *, duration=0, width=0, height=0, supports_streaming=None, ttl_seconds=None, **kwargs
    ) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        self.width = width
        self.height = height
        self.supports_streaming = bool(supports_streaming)
        self.ttl_seconds = ttl_seconds

    def json(self) -> dict[str, Any]:
        out = super().json()
        out.update(
            {
                "duration": self.duration,
                "width": self.width,
                "height": self.height,
                "supports_streaming": self.supports_streaming,
                "ttl_seconds": self.ttl_seconds,
            }
        )
        return out


class Animation(_DocumentMedia):
    """An animation (GIF) — a document with the ``Animated`` attribute."""

    def __init__(self, *, duration=0, width=0, height=0, **kwargs) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        self.width = width
        self.height = height

    def json(self) -> dict[str, Any]:
        out = super().json()
        out.update({"duration": self.duration, "width": self.width, "height": self.height})
        return out


class Audio(_DocumentMedia):
    """An audio file (``DocumentAttributeAudio`` without the voice flag)."""

    def __init__(self, *, duration=0, performer=None, title=None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        self.performer = performer
        self.title = title

    def json(self) -> dict[str, Any]:
        out = super().json()
        out.update({"duration": self.duration, "performer": self.performer, "title": self.title})
        return out


class Voice(_DocumentMedia):
    """A voice note (``DocumentAttributeAudio`` with the voice flag)."""

    def __init__(self, *, duration=0, waveform=None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        # the native core ships the waveform bytes URL-safe base64-encoded
        if isinstance(waveform, str):
            waveform = base64.urlsafe_b64decode(waveform + "=" * (-len(waveform) % 4))
        self.waveform: bytes | None = waveform

    def json(self) -> dict[str, Any]:
        out = super().json()
        out.update(
            {
                "duration": self.duration,
                "waveform": base64.urlsafe_b64encode(self.waveform).decode().rstrip("=")
                if self.waveform
                else None,
            }
        )
        return out


class VideoNote(_DocumentMedia):
    """A round video note."""

    def __init__(self, *, duration=0, length=0, **kwargs) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        self.length = length

    def json(self) -> dict[str, Any]:
        out = super().json()
        out.update({"duration": self.duration, "length": self.length})
        return out


class Sticker(_DocumentMedia):
    """A sticker — dimensions come from the image-size attribute and the
    animation/video-ness from Telegram's mime conventions. ``set_name`` is
    the short name of its set, looked up (and cached) when a message is
    parsed."""

    # (set id, access hash) -> short name, the most recent 250 sets
    _set_names: ClassVar[dict[tuple[int, int], str]] = {}

    def __init__(
        self,
        *,
        width=0,
        height=0,
        is_animated=None,
        is_video=None,
        emoji=None,
        set_name: str | None = None,
        set_id: list[int] | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.width = width
        self.height = height
        self.is_animated = bool(is_animated)
        self.is_video = bool(is_video)
        self.emoji = emoji
        self.set_name = set_name
        self._set_id: tuple[int, int] | None = (set_id[0], set_id[1]) if set_id else None

    async def _resolve_set_name(self, client: Client) -> None:
        """Fill ``set_name`` from the set's id, through the cache; a set
        Telegram no longer knows leaves it None, as in Pyrogram."""
        from ..errors import StickersetInvalid

        if self.set_name is not None or self._set_id is None:
            return
        cache = Sticker._set_names
        name = cache.get(self._set_id)
        if name is None:
            try:
                name = await client._call(
                    client._require_client().get_sticker_set_name, *self._set_id
                )
            except StickersetInvalid:
                return
            cache[self._set_id] = name
            if len(cache) > 250:
                for stale in list(cache)[:50]:
                    del cache[stale]
        self.set_name = name

    def json(self) -> dict[str, Any]:
        out = super().json()
        out.update(
            {
                "width": self.width,
                "height": self.height,
                "is_animated": self.is_animated,
                "is_video": self.is_video,
                "emoji": self.emoji,
                "set_name": self.set_name,
            }
        )
        return out


class Document(_DocumentMedia):
    """A plain file — every attribute-less document lands here."""


# schema kind string -> type (the message fields are built from these)
MEDIA_KIND_TYPES: dict[str, type[_DocumentMedia]] = {
    "video": Video,
    "audio": Audio,
    "voice": Voice,
    "animation": Animation,
    "document": Document,
    "sticker": Sticker,
    "video_note": VideoNote,
}

__all__ = [
    "Animation",
    "Audio",
    "Document",
    "Sticker",
    "Video",
    "VideoNote",
    "Voice",
]
