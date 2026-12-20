"""The ``InputMedia`` descriptors taken by ``Client.edit_message_media`` and
``Client.send_media_group``.

Constructor signatures match Pyrogram's (``show_caption_above_media`` is
keyword-only, past it). Each ``media`` takes the same four input kinds the
send methods accept (path, URL, ``file_id``, bytes).
"""

from __future__ import annotations

from typing import Any, BinaryIO, ClassVar

from ..enums import ParseMode
from .message_entity import MessageEntity
from .object import Object


class InputMedia(Object):
    """A media file to send in an album or to put in an edited message.

    The base of the ``InputMedia*`` classes: build one of those and pass it
    to :meth:`Client.edit_message_media` (or a shortcut such as
    :meth:`~oxigram.types.CallbackQuery.edit_message_media`), or a list of
    them to :meth:`Client.send_media_group`.

    Attributes:
        media (str | BinaryIO): The file: a local file path (a ``str`` naming a
            file that exists, or a :class:`~pathlib.Path`), an HTTP(S) URL for
            Telegram to download, the ``file_id`` of a file already on
            Telegram, or raw bytes or a binary file object (its ``.name``, if
            any, names the upload).
        caption (str): The caption to send with it. When editing a message,
            ``""`` (the default) clears the caption and ``None`` keeps the one
            the message has; in an album, ``None`` sends no caption.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
            unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
    """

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
    """A photo to send in an album or to put in an edited message.

    Attributes:
        media (str | BinaryIO): The photo: a local file path (a ``str`` naming a
            file that exists, or a :class:`~pathlib.Path`), an HTTP(S) URL for
            Telegram to download, the ``file_id`` of a file already on
            Telegram, or raw bytes or a binary file object (its ``.name``, if
            any, names the upload).
        caption (str): The caption to send with it. When editing a message,
            ``""`` (the default) clears the caption and ``None`` keeps the one
            the message has; in an album, ``None`` sends no caption.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
            unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        has_spoiler (bool): Cover the photo with a spoiler animation until
            it's tapped.
        show_caption_above_media (bool): Show the caption above the media
            instead of below it. In an album, one item asking for it puts every
            caption above. New past Pyrogram 2.0.106 and keyword-only.

    Example:
        ```python
        from oxigram.types import InputMediaPhoto

        # an album of two photos, captioned by the first
        await app.send_media_group(
            chat_id,
            [
                InputMediaPhoto("photo1.jpg", caption="Our trip"),
                InputMediaPhoto("https://example.com/photo2.jpg"),
            ],
        )

        # replace a message's media
        await app.edit_message_media(chat_id, message.id, InputMediaPhoto("new.jpg"))
        ```
    """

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


class InputMediaLivePhoto(InputMedia):
    """A live photo to send in an album or to put in an edited message: a
    still photo with a short video that plays when it's held.

    Neither file can be a URL. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        media (str | BinaryIO): The live photo's video, up to 10 seconds and
            10 MB: a local file path (a ``str`` naming a file that exists, or a
            :class:`~pathlib.Path`), the ``file_id`` of a video already on
            Telegram (such as a :attr:`~oxigram.types.LivePhoto.file_id`), or
            raw bytes or a binary file object.
        photo (str | BinaryIO): The still photo: a local file path, the
            ``file_id`` of a photo already on Telegram, or raw bytes or a binary
            file object (its ``.name``, if any, names the upload).
        caption (str): The caption to send with it. When editing a message,
            ``""`` (the default) clears the caption and ``None`` keeps the one
            the message has; in an album, ``None`` sends no caption.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
            unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        has_spoiler (bool): Cover the live photo with a spoiler animation
            until it's tapped.
        show_caption_above_media (bool): Show the caption above the media
            instead of below it. In an album, one item asking for it puts every
            caption above.

    Example:
        ```python
        from oxigram.types import InputMediaLivePhoto, InputMediaPhoto

        await app.send_media_group(
            chat_id,
            [
                InputMediaLivePhoto("clip.mp4", "still.jpg", caption="Fireworks"),
                InputMediaPhoto("photo.jpg"),
            ],
        )
        ```
    """

    _kind: ClassVar[str] = "live_photo"

    def __init__(
        self,
        media: str | BinaryIO | Any,
        photo: str | BinaryIO | Any,
        caption: str | None = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        has_spoiler: bool | None = None,
        *,
        show_caption_above_media: bool | None = None,
    ) -> None:
        super().__init__(media, caption, parse_mode, caption_entities)
        self.photo = photo
        self.has_spoiler = has_spoiler
        self.show_caption_above_media = show_caption_above_media

    def _to_native_meta(self) -> dict[str, Any]:
        return {
            "kind": self._kind,
            "has_spoiler": bool(self.has_spoiler),
            "show_caption_above_media": bool(self.show_caption_above_media),
        }


class InputMediaVideo(InputMedia):
    """A video to send in an album or to put in an edited message.

    Attributes:
        media (str | BinaryIO): The video: a local file path (a ``str`` naming a
            file that exists, or a :class:`~pathlib.Path`), an HTTP(S) URL for
            Telegram to download, the ``file_id`` of a file already on
            Telegram, or raw bytes or a binary file object (its ``.name``, if
            any, names the upload).
        thumb (str | BinaryIO): A thumbnail for the file: a local file path,
            raw bytes or a binary file object.
        caption (str): The caption to send with it. When editing a message,
            ``""`` (the default) clears the caption and ``None`` keeps the one
            the message has; in an album, ``None`` sends no caption.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
            unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        width (int): The video's width in pixels.
        height (int): The video's height in pixels.
        duration (int): The video's length in seconds.
        supports_streaming (bool): Let the video play while it's still
            downloading. On by default.
        has_spoiler (bool): Cover the video with a spoiler animation until
            it's tapped.
        show_caption_above_media (bool): Show the caption above the media
            instead of below it. In an album, one item asking for it puts every
            caption above. New past Pyrogram 2.0.106 and keyword-only.
        cover (str | BinaryIO): A cover for the video, shown before it plays: a
            local file path, an HTTP(S) URL, the ``file_id`` of a photo already
            on Telegram, or raw bytes or a binary file object. New past Pyrogram
            2.0.106 and keyword-only.
        start_timestamp (int): Where the video starts playing, in seconds from
            its beginning. New past Pyrogram 2.0.106 and keyword-only.
    """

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
        cover: str | BinaryIO | Any = None,
        start_timestamp: int | None = None,
    ) -> None:
        super().__init__(media, caption, parse_mode, caption_entities)
        self.thumb = thumb
        self.width = width
        self.height = height
        self.duration = duration
        self.supports_streaming = supports_streaming
        self.has_spoiler = has_spoiler
        self.show_caption_above_media = show_caption_above_media
        self.cover = cover
        self.start_timestamp = start_timestamp

    def _to_native_meta(self) -> dict[str, Any]:
        meta = {
            "kind": self._kind,
            "has_spoiler": bool(self.has_spoiler),
            "show_caption_above_media": bool(self.show_caption_above_media),
            "width": int(self.width or 0),
            "height": int(self.height or 0),
            "duration": int(self.duration or 0),
            "supports_streaming": bool(self.supports_streaming),
        }
        # past Pyrogram 2.0.106: only sent when given
        if self.start_timestamp is not None:
            meta["start_timestamp"] = int(self.start_timestamp)
        return meta


class InputMediaAudio(InputMedia):
    """An audio file to send in an album or to put in an edited message.

    Attributes:
        media (str | BinaryIO): The audio file: a local file path (a ``str`` naming a
            file that exists, or a :class:`~pathlib.Path`), an HTTP(S) URL for
            Telegram to download, the ``file_id`` of a file already on
            Telegram, or raw bytes or a binary file object (its ``.name``, if
            any, names the upload).
        thumb (str | BinaryIO): A thumbnail for the file: a local file path,
            raw bytes or a binary file object.
        caption (str): The caption to send with it. When editing a message,
            ``""`` (the default) clears the caption and ``None`` keeps the one
            the message has; in an album, ``None`` sends no caption.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
            unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        duration (int): The audio's length in seconds.
        performer (str): The performer shown in the music player.
        title (str): The track title shown in the music player.
    """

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


class InputMediaVoiceNote(InputMedia):
    """A voice note to send in a rich message (:class:`~oxigram.types.InputRichBlockVoiceNote`,
    :class:`~oxigram.types.InputRichMessageMedia`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        media (str | BinaryIO): The voice note, in OGG with Opus (other
            formats are sent as audio or documents): a local file path (a
            ``str`` naming a file that exists, or a :class:`~pathlib.Path`),
            an HTTP(S) URL for Telegram to download, the ``file_id`` of a file
            already on Telegram, or raw bytes or a binary file object (its
            ``.name``, if any, names the upload).
        caption (str): The caption to send with it; rich messages ignore it.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
            unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        duration (int): The voice note's length in seconds.
    """

    _kind: ClassVar[str] = "voice"

    def __init__(
        self,
        media: str | BinaryIO | Any,
        caption: str | None = "",
        parse_mode: ParseMode | None = None,
        caption_entities: list[MessageEntity] | None = None,
        duration: int = 0,
    ) -> None:
        super().__init__(media, caption, parse_mode, caption_entities)
        self.duration = duration

    def _to_native_meta(self) -> dict[str, Any]:
        return {"kind": self._kind, "duration": int(self.duration or 0)}


class InputMediaAnimation(InputMedia):
    """An animation (a GIF or a silent video) to put in an edited message.

    It is always sent as streamable, like :meth:`Client.send_animation`
    sends animations. Albums can't hold animations:
    :meth:`Client.send_media_group` raises ``ValueError`` for one.

    Attributes:
        media (str | BinaryIO): The animation: a local file path (a ``str`` naming a
            file that exists, or a :class:`~pathlib.Path`), an HTTP(S) URL for
            Telegram to download, the ``file_id`` of a file already on
            Telegram, or raw bytes or a binary file object (its ``.name``, if
            any, names the upload).
        thumb (str | BinaryIO): A thumbnail for the file: a local file path,
            raw bytes or a binary file object.
        caption (str): The caption to send with it. When editing a message,
            ``""`` (the default) clears the caption and ``None`` keeps the one
            the message has; in an album, ``None`` sends no caption.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
            unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
        width (int): The animation's width in pixels.
        height (int): The animation's height in pixels.
        duration (int): The animation's length in seconds.
        has_spoiler (bool): Cover the animation with a spoiler animation until
            it's tapped.
        show_caption_above_media (bool): Show the caption above the media
            instead of below it. In an album, one item asking for it puts every
            caption above. New past Pyrogram 2.0.106 and keyword-only.
    """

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
    """A file sent as a document, in an album or in an edited message.

    Attributes:
        media (str | BinaryIO): The file: a local file path (a ``str`` naming a
            file that exists, or a :class:`~pathlib.Path`), an HTTP(S) URL for
            Telegram to download, the ``file_id`` of a file already on
            Telegram, or raw bytes or a binary file object (its ``.name``, if
            any, names the upload).
        thumb (str | BinaryIO): A thumbnail for the file: a local file path,
            raw bytes or a binary file object.
        caption (str): The caption to send with it. When editing a message,
            ``""`` (the default) clears the caption and ``None`` keeps the one
            the message has; in an album, ``None`` sends no caption.
        parse_mode (ParseMode): How to parse ``caption``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
            unless :meth:`Client.set_parse_mode` changed it.
        caption_entities (list[MessageEntity]): Formatting entities to send
            with ``caption``, instead of parsing it. ``caption`` is then sent
            verbatim.
    """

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


class InputMediaSticker(InputMedia):
    """A sticker to attach to a poll option (:class:`~oxigram.types.InputPollOption`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        media (str | BinaryIO): The sticker: a local file path (a ``str``
            naming a file that exists, or a :class:`~pathlib.Path`) of a
            ``.webp``, ``.tgs`` or ``.webm`` sticker, an HTTP(S) URL of a
            ``.webp`` sticker for Telegram to download, the ``file_id`` of a
            sticker already on Telegram, or raw bytes or a binary file object
            (its ``.name``, if any, names the upload).
        emoji (str): The emoji the sticker stands for; for uploaded stickers
            only.
    """

    _kind: ClassVar[str] = "sticker"

    def __init__(self, media: str | BinaryIO | Any, emoji: str | None = None) -> None:
        super().__init__(media, None)
        self.emoji = emoji

    def _to_native_meta(self) -> dict[str, Any]:
        return {"kind": self._kind, "emoji": self.emoji}


class InputMediaLocation(InputMedia):
    """A location to attach to a poll, a quiz's explanation or a poll option
    (:meth:`Client.send_poll`, :class:`~oxigram.types.InputPollOption`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        latitude (float): The location's latitude.
        longitude (float): The location's longitude.
        horizontal_accuracy (float): The radius of uncertainty of the
            location, in meters: 0-1500.
    """

    _kind: ClassVar[str] = "location"

    def __init__(
        self, latitude: float, longitude: float, horizontal_accuracy: float | None = None
    ) -> None:
        super().__init__(None, None)
        self.latitude = latitude
        self.longitude = longitude
        self.horizontal_accuracy = horizontal_accuracy

    def _to_native_meta(self) -> dict[str, Any]:
        return {
            "kind": self._kind,
            "latitude": float(self.latitude),
            "longitude": float(self.longitude),
            "horizontal_accuracy": self.horizontal_accuracy,
        }

    def __repr__(self) -> str:
        return f"InputMediaLocation(latitude={self.latitude!r}, longitude={self.longitude!r})"


class InputMediaVenue(InputMedia):
    """A venue to attach to a poll, a quiz's explanation or a poll option
    (:meth:`Client.send_poll`, :class:`~oxigram.types.InputPollOption`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        latitude (float): The venue's latitude.
        longitude (float): The venue's longitude.
        title (str): The venue's name.
        address (str): The venue's address.
        foursquare_id (str): The venue's Foursquare id.
        foursquare_type (str): The venue's Foursquare type, such as
            ``"arts_entertainment/default"`` or ``"food/icecream"``.
        google_place_id (str): The venue's Google Places id, used instead of
            ``foursquare_id`` when given.
        google_place_type (str): The venue's Google Places type.
    """

    _kind: ClassVar[str] = "venue"

    def __init__(
        self,
        latitude: float,
        longitude: float,
        title: str,
        address: str,
        foursquare_id: str | None = None,
        foursquare_type: str | None = None,
        google_place_id: str | None = None,
        google_place_type: str | None = None,
    ) -> None:
        super().__init__(None, None)
        self.latitude = latitude
        self.longitude = longitude
        self.title = title
        self.address = address
        self.foursquare_id = foursquare_id
        self.foursquare_type = foursquare_type
        self.google_place_id = google_place_id
        self.google_place_type = google_place_type

    def _to_native_meta(self) -> dict[str, Any]:
        if self.google_place_id:
            provider, venue_id, venue_type = (
                "gplaces",
                self.google_place_id,
                self.google_place_type or "",
            )
        elif self.foursquare_id:
            provider, venue_id, venue_type = (
                "foursquare",
                self.foursquare_id,
                self.foursquare_type or "",
            )
        else:
            provider, venue_id, venue_type = "", "", ""
        return {
            "kind": self._kind,
            "latitude": float(self.latitude),
            "longitude": float(self.longitude),
            "title": self.title,
            "address": self.address,
            "provider": provider,
            "venue_id": venue_id,
            "venue_type": venue_type,
        }

    def __repr__(self) -> str:
        return f"InputMediaVenue(title={self.title!r})"


class InputMediaLink(InputMedia):
    """An HTTP link to attach to a poll option
    (:class:`~oxigram.types.InputPollOption`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        url (str): The link's HTTP(S) URL.
    """

    _kind: ClassVar[str] = "link"

    def __init__(self, url: str) -> None:
        super().__init__(None, None)
        self.url = url

    def _to_native_meta(self) -> dict[str, Any]:
        return {"kind": self._kind, "url": self.url}

    def __repr__(self) -> str:
        return f"InputMediaLink(url={self.url!r})"


class InputPaidMedia(Object):
    """A photo or video to send as paid media, with
    :meth:`Client.send_paid_media`: :class:`InputPaidMediaPhoto` or
    :class:`InputPaidMediaVideo`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        media (str | BinaryIO): The file: a local file path (a ``str`` naming a
            file that exists, or a :class:`~pathlib.Path`), an HTTP(S) URL for
            Telegram to download, the ``file_id`` of a file already on
            Telegram, or raw bytes or a binary file object (its ``.name``, if
            any, names the upload).
    """

    _kind: ClassVar[str] = ""

    def __init__(self, media: str | BinaryIO | Any) -> None:
        self.media = media

    def _to_native_meta(self) -> dict[str, Any]:
        return {"kind": self._kind}

    def __repr__(self) -> str:
        return f"{type(self).__name__}(media={self.media!r})"


class InputPaidMediaPhoto(InputPaidMedia):
    """A photo to send as paid media.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        media (str | BinaryIO): The photo: a local file path (a ``str`` naming a
            file that exists, or a :class:`~pathlib.Path`), an HTTP(S) URL for
            Telegram to download, the ``file_id`` of a file already on
            Telegram, or raw bytes or a binary file object (its ``.name``, if
            any, names the upload).
    """

    _kind: ClassVar[str] = "photo"


class InputPaidMediaLivePhoto(InputPaidMedia):
    """A live photo to send as paid media: a still photo with a short video.

    Neither file can be a URL. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        media (str | BinaryIO): The live photo's video: a local file path (a
            ``str`` naming a file that exists, or a :class:`~pathlib.Path`),
            the ``file_id`` of a video already on Telegram, or raw bytes or a
            binary file object.
        photo (str | BinaryIO): The still photo: a local file path, the
            ``file_id`` of a photo already on Telegram, or raw bytes or a binary
            file object.
    """

    _kind: ClassVar[str] = "live_photo"

    def __init__(self, media: str | BinaryIO | Any, photo: str | BinaryIO | Any) -> None:
        super().__init__(media)
        self.photo = photo


class InputPaidMediaVideo(InputPaidMedia):
    """A video to send as paid media.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        media (str | BinaryIO): The video: a local file path (a ``str`` naming a
            file that exists, or a :class:`~pathlib.Path`), an HTTP(S) URL for
            Telegram to download, the ``file_id`` of a file already on
            Telegram, or raw bytes or a binary file object (its ``.name``, if
            any, names the upload).
        thumbnail (str | BinaryIO): A thumbnail for the file: a local file path,
            raw bytes or a binary file object.
        cover (str | BinaryIO): A cover for the video, shown before it plays: a
            local file path, an HTTP(S) URL, the ``file_id`` of a photo already
            on Telegram, or raw bytes or a binary file object.
        start_timestamp (int): Where the video starts playing, in seconds from
            its beginning.
        width (int): The video's width in pixels.
        height (int): The video's height in pixels.
        duration (int): The video's length in seconds.
        supports_streaming (bool): Let the video play while it's still
            downloading. On by default.
    """

    _kind: ClassVar[str] = "video"

    def __init__(
        self,
        media: str | BinaryIO | Any,
        *,
        thumbnail: str | BinaryIO | Any = None,
        cover: str | BinaryIO | Any = None,
        start_timestamp: int | None = None,
        width: int = 0,
        height: int = 0,
        duration: int = 0,
        supports_streaming: bool = True,
    ) -> None:
        super().__init__(media)
        self.thumbnail = thumbnail
        self.cover = cover
        self.start_timestamp = start_timestamp
        self.width = width
        self.height = height
        self.duration = duration
        self.supports_streaming = supports_streaming

    def _to_native_meta(self) -> dict[str, Any]:
        meta: dict[str, Any] = {
            "kind": self._kind,
            "width": int(self.width or 0),
            "height": int(self.height or 0),
            "duration": int(self.duration or 0),
            "supports_streaming": bool(self.supports_streaming),
        }
        if self.start_timestamp is not None:
            meta["start_timestamp"] = int(self.start_timestamp)
        return meta
