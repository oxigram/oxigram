"""Photo message media (the first media tier, see DESIGN.md §4.3)."""

from __future__ import annotations

from datetime import datetime
from typing import Any


class Thumbnail:
    """One size of a photo.

    Instances are built from the native schema dicts; like Pyrogram, every
    thumbnail carries its own re-usable ``file_id`` (the size rides inside
    it, so the ``file_id`` of a thumbnail differs from its photo's).
    """

    def __init__(
        self,
        *,
        file_id: str | None = None,
        file_unique_id: str | None = None,
        width: int | None = None,
        height: int | None = None,
        file_size: int | None = None,
        **_extra: Any,
    ) -> None:
        self.file_id = file_id
        self.file_unique_id = file_unique_id
        self.width = width
        self.height = height
        self.file_size = file_size

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Thumbnail | None:
        if data is None:
            return None
        return cls(**data)

    def json(self) -> dict[str, Any]:
        return {
            "file_id": self.file_id,
            "file_unique_id": self.file_unique_id,
            "width": self.width,
            "height": self.height,
            "file_size": self.file_size,
        }

    def __repr__(self) -> str:
        return (
            f"Thumbnail(width={self.width!r}, height={self.height!r}, file_size={self.file_size!r})"
        )


class Photo:
    """A photo (Pyrogram-compatible subset: the file ids, the main size's
    dimensions and the thumbnails).

    ``file_id`` is packed in the Bot API / TDLib wire format by the native
    core, so it can be passed straight back to :meth:`~Client.send_photo`
    (and is interchangeable with Bot API photo file ids).
    """

    def __init__(
        self,
        *,
        file_id: str | None = None,
        file_unique_id: str | None = None,
        width: int | None = None,
        height: int | None = None,
        file_size: int | None = None,
        date: int | None = None,
        ttl_seconds: int | None = None,
        thumbs: list[dict[str, Any]] | None = None,
        **_extra: Any,
    ) -> None:
        self.file_id = file_id
        self.file_unique_id = file_unique_id
        self.width = width
        self.height = height
        self.file_size = file_size
        self.date = datetime.fromtimestamp(date) if date else None
        self.ttl_seconds = ttl_seconds
        # Schema thumbs are plain dicts (the core emits one per plain size).
        self.thumbs: list[Thumbnail] | None = (
            [Thumbnail(**thumb) for thumb in thumbs] if thumbs else None
        )

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Photo | None:
        if data is None:
            return None
        return cls(**data)

    def json(self) -> dict[str, Any]:
        return {
            "file_id": self.file_id,
            "file_unique_id": self.file_unique_id,
            "width": self.width,
            "height": self.height,
            "file_size": self.file_size,
            "date": int(self.date.timestamp()) if self.date else None,
            "ttl_seconds": self.ttl_seconds,
            "thumbs": [thumb.json() for thumb in self.thumbs] if self.thumbs else None,
        }

    def __repr__(self) -> str:
        return (
            f"Photo(file_id={self.file_id!r}, width={self.width!r}, "
            f"height={self.height!r}, file_size={self.file_size!r})"
        )


__all__ = ["Photo", "Thumbnail"]
