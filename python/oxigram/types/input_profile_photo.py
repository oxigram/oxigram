"""Profile photos to set (past Pyrogram 2.0.106): `InputProfilePhoto`,
`InputProfilePhotoStatic` and `InputProfilePhotoAnimated`."""

from __future__ import annotations

from typing import Any, BinaryIO

from .object import Object


class InputProfilePhoto(Object):
    """A profile photo to set: an :class:`InputProfilePhotoStatic` or an
    :class:`InputProfilePhotoAnimated`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"static"`` or ``"animated"``.
    """

    type: str


class InputProfilePhotoStatic(InputProfilePhoto):
    """A still profile photo, a JPEG.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"static"``.
        photo (str | BinaryIO): The photo: a local file path, or raw bytes or
            a binary file object. Profile photos are always uploaded anew.
    """

    def __init__(self, photo: str | BinaryIO | Any) -> None:
        self.type = "static"
        self.photo = photo


class InputProfilePhotoAnimated(InputProfilePhoto):
    """An animated profile photo, an MPEG4 video.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"animated"``.
        animation (str | BinaryIO): The video: a local file path, or raw bytes
            or a binary file object. Profile photos are always uploaded anew.
        main_frame_timestamp (float): Where the frame shown as the still
            photo is, in seconds. ``None`` for the first frame.
    """

    def __init__(
        self, animation: str | BinaryIO | Any, main_frame_timestamp: float | None = None
    ) -> None:
        self.type = "animated"
        self.animation = animation
        self.main_frame_timestamp = main_frame_timestamp
