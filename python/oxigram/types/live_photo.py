"""Live photos, past Pyrogram 2.0.106: a photo with a short video."""

from __future__ import annotations

from typing import Any

from .object import Object
from .photo import Photo


class LivePhoto(Object):
    """A live photo: a still photo with a short video that plays when it's
    held (``Message.live_photo``).

    The video's file details sit beside the photo, as in the Bot API's
    ``LivePhoto``. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        photo (Photo): The still photo, also in ``Message.photo``.
        file_id (str): An id for the video, to download it or send it again.
        file_unique_id (str): An id that stays the same for the video across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        width (int): The video's width, in pixels.
        height (int): The video's height, in pixels.
        duration (int): The length of the video, in seconds.
        mime_type (str): The video's MIME type.
        file_size (int): The size of the video, in bytes.
    """

    def __init__(
        self,
        *,
        photo: Photo | None = None,
        file_id: str | None = None,
        file_unique_id: str | None = None,
        width: int | None = None,
        height: int | None = None,
        duration: int | None = None,
        mime_type: str | None = None,
        file_size: int | None = None,
    ) -> None:
        self.photo = photo
        self.file_id = file_id
        self.file_unique_id = file_unique_id
        self.width = width
        self.height = height
        self.duration = duration
        self.mime_type = mime_type
        self.file_size = file_size

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> LivePhoto | None:
        if not data:
            return None
        return cls(
            photo=Photo._from_dict(data.get("photo")),
            file_id=data.get("file_id"),
            file_unique_id=data.get("file_unique_id"),
            width=data.get("width"),
            height=data.get("height"),
            duration=data.get("duration"),
            mime_type=data.get("mime_type"),
            file_size=data.get("file_size"),
        )

    def __repr__(self) -> str:
        return f"LivePhoto(file_id={self.file_id!r}, duration={self.duration!r})"


__all__ = ["LivePhoto"]
