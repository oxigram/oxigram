"""The ``InputMedia`` descriptors taken by ``Client.edit_message_media`` and
``Client.send_media_group``.

Constructor signatures match Pyrogram's (``show_caption_above_media`` is
keyword-only, past it); the native core resolves each
``media`` through the same four input kinds the send methods accept (path,
URL, ``file_id``, bytes).
"""

from __future__ import annotations

from typing import Any, BinaryIO, ClassVar

from ..enums import ParseMode
from .message_entity import MessageEntity
from .object import Object


class InputMedia(Object):
    """The descriptor base: a media source plus the caption that travels
    with it (``None`` keeps the caption of the message being edited)."""

    # The kind name the native core dispatches the edit on; only the
    # concrete descriptors carry a real one.
    _kind: ClassVar[str] = ""

    def __init__(
        self,
        media: str | BinaryIO | Any,
        caption: str | None = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
    ) -> None:
        self.media = media
        self.caption = caption
        self.parse_mode = parse_mode
        self.caption_entities = caption_entities

    def _to_native_meta(self) -> dict[str, Any]:
        """The kind descriptor the native core resolves the edit from."""
        return {"kind": self._kind}

    def __repr__(self) -> str:
        return f"{type(self).__name__}(media={self.media!r})"


class InputMediaPhoto(InputMedia):
    """A photo to swap in."""

    _kind: ClassVar[str] = "photo"

    def __init__(
        self,
        media: str | BinaryIO | Any,
        caption: str | None = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        *,
        show_caption_above_media: bool | None = None,
    ) -> None:
        super().__init__(media, caption, parse_mode, caption_entities)
        self.has_spoiler = has_spoiler
        self.show_caption_above_media = show_caption_above_media

    def _to_native_meta(self) -> dict[str, Any]:
        return {
            "kind": self._kind,
            "has_spoiler": bool(self.has_spoiler),
            "show_caption_above_media": bool(self.show_caption_above_media),
        }


class InputMediaVideo(InputMedia):
    """A video to swap in (streamable by default)."""

    _kind: ClassVar[str] = "video"

    def __init__(
        self,
        media: str | BinaryIO | Any,
        thumb: str | BinaryIO | Any = None,
        caption: str | None = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        width: int = 0,
        height: int = 0,
        duration: int = 0,
        supports_streaming: bool = True,
        has_spoiler: bool | None = None,
        *,
        show_caption_above_media: bool | None = None,
    ) -> None:
        super().__init__(media, caption, parse_mode, caption_entities)
        self.thumb = thumb
        self.width = width
        self.height = height
        self.duration = duration
        self.supports_streaming = supports_streaming
        self.has_spoiler = has_spoiler
        self.show_caption_above_media = show_caption_above_media

    def _to_native_meta(self) -> dict[str, Any]:
        return {
            "kind": self._kind,
            "has_spoiler": bool(self.has_spoiler),
            "show_caption_above_media": bool(self.show_caption_above_media),
            "width": int(self.width or 0),
            "height": int(self.height or 0),
            "duration": int(self.duration or 0),
            "supports_streaming": bool(self.supports_streaming),
        }


class InputMediaAudio(InputMedia):
    """An audio file to swap in."""

    _kind: ClassVar[str] = "audio"

    def __init__(
        self,
        media: str | BinaryIO | Any,
        thumb: str | BinaryIO | Any = None,
        caption: str | None = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        duration: int = 0,
        performer: str = "",
        title: str = "",
    ) -> None:
        super().__init__(media, caption, parse_mode, caption_entities)
        self.thumb = thumb
        self.duration = duration
        self.performer = performer
        self.title = title

    def _to_native_meta(self) -> dict[str, Any]:
        return {
            "kind": self._kind,
            "duration": int(self.duration or 0),
            "performer": self.performer,
            "title": self.title,
        }


class InputMediaAnimation(InputMedia):
    """An animation (GIF) to swap in — always streamable, like
    ``Client.send_animation``."""

    _kind: ClassVar[str] = "animation"

    def __init__(
        self,
        media: str | BinaryIO | Any,
        thumb: str | BinaryIO | Any = None,
        caption: str | None = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        width: int = 0,
        height: int = 0,
        duration: int = 0,
        has_spoiler: bool | None = None,
        *,
        show_caption_above_media: bool | None = None,
    ) -> None:
        super().__init__(media, caption, parse_mode, caption_entities)
        self.thumb = thumb
        self.width = width
        self.height = height
        self.duration = duration
        self.has_spoiler = has_spoiler
        self.show_caption_above_media = show_caption_above_media

    def _to_native_meta(self) -> dict[str, Any]:
        return {
            "kind": self._kind,
            "has_spoiler": bool(self.has_spoiler),
            "show_caption_above_media": bool(self.show_caption_above_media),
            "width": int(self.width or 0),
            "height": int(self.height or 0),
            "duration": int(self.duration or 0),
        }


class InputMediaDocument(InputMedia):
    """A generic file to swap in."""

    _kind: ClassVar[str] = "document"

    def __init__(
        self,
        media: str | BinaryIO | Any,
        thumb: str | BinaryIO | Any = None,
        caption: str | None = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
    ) -> None:
        super().__init__(media, caption, parse_mode, caption_entities)
        self.thumb = thumb
