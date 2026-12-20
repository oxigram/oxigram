"""Photo message media."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..utils import datetime_to_timestamp
from ._from_dict import FromDict


class Thumbnail(FromDict):
    """One smaller size of a photo, or a preview image of a document.

    Found in the ``thumbs`` of :class:`Photo` and of the document types
    (videos, audio files, stickers, ...).

    Attributes:
        file_id (str): An id for this size alone, to download it or send it
            again. Every thumbnail carries its own ``file_id`` (the size is
            packed inside it), so it differs from its photo's.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        width (int): The width, in pixels.
        height (int): The height, in pixels.
        file_size (int): The size, in bytes.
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

    def json(self) -> dict[str, Any]:
        """Return this thumbnail as a plain dict.

        Returns:
            The attributes, keyed by name.
        """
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


class Photo(FromDict):
    """A photo: its largest size, plus the smaller ones as thumbnails.

    It covers what Pyrogram's ``Photo`` has: the file ids, the dimensions of
    the main size and the thumbnails. ``file_id`` uses the Bot API's format,
    so it can be passed straight back to
    :meth:`~oxigram.Client.send_photo` and is interchangeable with Bot API
    photo file ids.

    Attributes:
        file_id (str): An id for the photo's largest size, to download it or
            send it again.
        file_unique_id (str): An id that stays the same for this photo
            across accounts and over time, to tell photos apart. It can't be
            used to download or send the photo.
        width (int): The width of the largest size, in pixels.
        height (int): The height of the largest size, in pixels.
        file_size (int): The size of the largest size, in bytes.
        date (datetime): When the photo was uploaded, in local time.
        ttl_seconds (int): For a self-destructing photo, how many seconds it
            stays viewable once opened. ``None`` for ordinary photos.
        thumbs (list[Thumbnail]): The smaller sizes, each with its own
            ``file_id``. ``None`` when there are none.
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

    def json(self) -> dict[str, Any]:
        """Return this photo as a plain dict.

        Returns:
            The attributes, keyed by name: ``date`` as a Unix timestamp and
            ``thumbs`` as a list of dicts.
        """
        return {
            "file_id": self.file_id,
            "file_unique_id": self.file_unique_id,
            "width": self.width,
            "height": self.height,
            "file_size": self.file_size,
            "date": datetime_to_timestamp(self.date),
            "ttl_seconds": self.ttl_seconds,
            "thumbs": [thumb.json() for thumb in self.thumbs] if self.thumbs else None,
        }

    def __repr__(self) -> str:
        return (
            f"Photo(file_id={self.file_id!r}, width={self.width!r}, "
            f"height={self.height!r}, file_size={self.file_size!r})"
        )


__all__ = ["Photo", "Thumbnail"]
