"""Sticker sets past Pyrogram 2.0.106: `StickerSet`, the `InputSticker`
the set methods take, `MaskPosition`, and the `File` an upload makes."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, BinaryIO

from .media import Sticker
from .object import Object
from .photo import Thumbnail

if TYPE_CHECKING:
    from ..client import Client


class MaskPosition(Object):
    """Where a mask sticker goes on a face.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        point (str): The part of the face the mask is placed relative to:
            ``"forehead"``, ``"eyes"``, ``"mouth"`` or ``"chin"``.
        x_shift (float): The shift along the X axis, in widths of the mask
            scaled to the face: ``-1.0`` puts the mask one width to the left
            of the default position.
        y_shift (float): The shift along the Y axis, in heights of the mask
            scaled to the face: ``1.0`` puts the mask one height below the
            default position.
        scale (float): The mask's scale: ``2.0`` doubles its size.
    """

    def __init__(
        self, point: str, x_shift: float = 0.0, y_shift: float = 0.0, scale: float = 1.0
    ) -> None:
        self.point = point
        self.x_shift = x_shift
        self.y_shift = y_shift
        self.scale = scale

    def _write(self) -> dict[str, Any]:
        return {
            "point": self.point,
            "x_shift": self.x_shift,
            "y_shift": self.y_shift,
            "scale": self.scale,
        }


class InputSticker(Object):
    """A sticker to add to a sticker set, for
    :meth:`Client.create_new_sticker_set`, :meth:`Client.add_sticker_to_set`
    and :meth:`Client.replace_sticker_in_set`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        sticker (str | BinaryIO): The sticker file: a ``file_id`` (of a file
            :meth:`Client.upload_sticker_file` uploaded, or of a sticker),
            an HTTP(S) URL, a local file path, or raw bytes or a binary file
            object. Animated and video stickers can't come from a URL.
        format (str): The file's format: ``"static"`` (a WEBP or PNG
            image), ``"animated"`` (a TGS animation) or ``"video"`` (a WEBM
            video).
        emoji_list (list[str]): The 1 to 20 emoji the sticker stands for.
        mask_position (MaskPosition): Where the sticker goes on a face, for
            stickers of mask sets. ``None`` otherwise.
        keywords (list[str]): Up to 20 search keywords for the sticker, of
            64 characters at most in all, for regular and custom emoji
            stickers. ``None`` for none.
    """

    def __init__(
        self,
        sticker: str | BinaryIO | Any,
        format: str,
        emoji_list: list[str],
        mask_position: MaskPosition | None = None,
        keywords: list[str] | None = None,
    ) -> None:
        self.sticker = sticker
        self.format = format
        self.emoji_list = emoji_list
        self.mask_position = mask_position
        self.keywords = keywords

    def _write(self) -> dict[str, Any]:
        """The sticker's set item, without its file (which crosses on its
        own, as bytes or a string)."""
        return {
            "format": self.format,
            "emoji_list": list(self.emoji_list),
            "mask_position": self.mask_position._write() if self.mask_position else None,
            "keywords": list(self.keywords or []),
        }


class StickerSet(Object):
    """A sticker set, as :meth:`Client.get_sticker_set` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        name (str): The set's short name, the one in its ``t.me/addstickers``
            link.
        title (str): The set's title.
        sticker_type (str): The kind of stickers in the set: ``"regular"``,
            ``"mask"`` or ``"custom_emoji"``.
        stickers (list[Sticker]): The stickers, in the set's order.
        thumbnail (Thumbnail): The set's own thumbnail. ``None`` when it has
            none, and shows its first sticker instead.
    """

    def __init__(
        self,
        *,
        name: str,
        title: str,
        sticker_type: str,
        stickers: list[Sticker] | None = None,
        thumbnail: Thumbnail | None = None,
    ) -> None:
        self.name = name
        self.title = title
        self.sticker_type = sticker_type
        self.stickers = stickers or []
        self.thumbnail = thumbnail

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> StickerSet:
        return cls(
            name=data["name"],
            title=data["title"],
            sticker_type=data.get("sticker_type") or "regular",
            stickers=[Sticker(**sticker) for sticker in data.get("stickers") or []],
            thumbnail=Thumbnail._from_dict(data.get("thumbnail")),
        )


class File(Object):
    """A file uploaded to Telegram, as :meth:`Client.upload_sticker_file`
    returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        file_id (str): An id for the file, to use it in sticker sets or
            download it.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        file_size (int): The size of the file, in bytes.
    """

    def __init__(
        self,
        *,
        file_id: str,
        file_unique_id: str,
        file_size: int | None = None,
        **_extra: Any,
    ) -> None:
        self.file_id = file_id
        self.file_unique_id = file_unique_id
        self.file_size = file_size
