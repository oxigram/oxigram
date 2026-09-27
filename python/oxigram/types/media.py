"""Document message media (M2's media tier, see DESIGN.md §2.2).

Pyrogram's document-derived types — every one of them is a Telegram
"document" on the wire, distinguished only by its attributes. The file ids
are packed in the Bot API / TDLib format by the native core, so they can be
passed straight back to the ``send_*`` methods (and are interchangeable with
Bot API document file ids).
"""

from __future__ import annotations

import base64
from datetime import datetime
from typing import Any

from .photo import Thumbnail


class _DocumentMedia:
    """The shared document identity fields (Pyrogram's document base)."""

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
            "date": int(self.date.timestamp()) if self.date else None,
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
    animation/video-ness from Telegram's mime conventions."""

    def __init__(
        self, *, width=0, height=0, is_animated=None, is_video=None, emoji=None, **kwargs
    ) -> None:
        super().__init__(**kwargs)
        self.width = width
        self.height = height
        self.is_animated = bool(is_animated)
        self.is_video = bool(is_video)
        self.emoji = emoji

    def json(self) -> dict[str, Any]:
        out = super().json()
        out.update(
            {
                "width": self.width,
                "height": self.height,
                "is_animated": self.is_animated,
                "is_video": self.is_video,
                "emoji": self.emoji,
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
    "MEDIA_KIND_TYPES",
    "Animation",
    "Audio",
    "Document",
    "Sticker",
    "Thumbnail",
    "Video",
    "VideoNote",
    "Voice",
]
