"""Document message media: videos, animations, audio, voice notes, stickers and files.

Every one of these types is a Telegram "document", told apart only by the
attributes it carries. The file ids use the Bot API's format, so they can be
passed straight back to the ``send_*`` methods and are interchangeable with
Bot API document file ids.
"""

from __future__ import annotations

import base64
from datetime import datetime
from typing import TYPE_CHECKING, Any, ClassVar

from ..utils import datetime_to_timestamp
from .object import Object
from .photo import Photo, Thumbnail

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
        """Return this file as a plain dict.

        Returns:
            The attributes, keyed by name: ``date`` as a Unix timestamp and
            ``thumbs`` as a list of dicts.
        """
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
    """A video: not a round video note, and not an animation.

    Attributes:
        file_id (str): An id for the file, to download it or send it again.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        file_name (str): The file's original name. ``None`` when it was sent
            without one.
        mime_type (str): The file's MIME type.
        file_size (int): The size of the file, in bytes.
        date (datetime): When the file was uploaded, in local time.
        thumbs (list[Thumbnail]): Preview images of the file. ``None`` when it
            has none.
        duration (int): The length of the video, in seconds; ``0`` when
            unknown.
        width (int): The width, in pixels.
        height (int): The height, in pixels.
        supports_streaming (bool): Whether the video can be played while it
            downloads.
        ttl_seconds (int): For a self-destructing video, how many seconds it
            stays viewable once opened. ``None`` for ordinary videos.
        cover (Photo): The cover the message shows for the video, set for
            this message alone. ``None`` without one. New in oxigram, past
            Pyrogram 2.0.106.
        start_timestamp (int): The second the video starts playing from in
            this message. ``None`` to play it from the start. New in oxigram,
            past Pyrogram 2.0.106.
        qualities (list[VideoQuality]): The other qualities the video is
            available in. ``None`` when there are none. New in oxigram, past
            Pyrogram 2.0.106.
    """

    def __init__(
        self,
        *,
        duration=0,
        width=0,
        height=0,
        supports_streaming=None,
        ttl_seconds=None,
        cover: dict[str, Any] | None = None,
        start_timestamp: int | None = None,
        qualities: list[dict[str, Any]] | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        self.width = width
        self.height = height
        self.supports_streaming = bool(supports_streaming)
        self.ttl_seconds = ttl_seconds
        self.cover = Photo._from_dict(cover)
        self.start_timestamp = start_timestamp
        self.qualities: list[VideoQuality] | None = (
            [VideoQuality(**quality) for quality in qualities] if qualities else None
        )

    def json(self) -> dict[str, Any]:
        """Return this video as a plain dict.

        Returns:
            The attributes, keyed by name: ``date`` as a Unix timestamp,
            ``thumbs`` as a list of dicts.
        """
        out = super().json()
        out.update(
            {
                "duration": self.duration,
                "width": self.width,
                "height": self.height,
                "supports_streaming": self.supports_streaming,
                "ttl_seconds": self.ttl_seconds,
                "cover": self.cover.json() if self.cover else None,
                "start_timestamp": self.start_timestamp,
                "qualities": [quality.json() for quality in self.qualities]
                if self.qualities
                else None,
            }
        )
        return out


class VideoQuality(Object):
    """One more quality a video is available in (``Video.qualities``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        file_id (str): An id for the file in this quality, to download it or
            send it again.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        width (int): The width, in pixels.
        height (int): The height, in pixels.
        codec (str): The codec the video is encoded with, such as ``"h264"``,
            ``"h265"`` or ``"av01"``. ``None`` when unknown.
        file_size (int): The size of the file, in bytes.
    """

    def __init__(
        self,
        *,
        file_id: str | None = None,
        file_unique_id: str | None = None,
        width: int | None = None,
        height: int | None = None,
        codec: str | None = None,
        file_size: int | None = None,
        **_extra: Any,
    ) -> None:
        self.file_id = file_id
        self.file_unique_id = file_unique_id
        self.width = width
        self.height = height
        self.codec = codec
        self.file_size = file_size

    def json(self) -> dict[str, Any]:
        """Return this quality as a plain dict.

        Returns:
            The attributes, keyed by name.
        """
        return {
            "file_id": self.file_id,
            "file_unique_id": self.file_unique_id,
            "width": self.width,
            "height": self.height,
            "codec": self.codec,
            "file_size": self.file_size,
        }

    def __repr__(self) -> str:
        return f"VideoQuality(width={self.width!r}, height={self.height!r}, codec={self.codec!r})"


class Animation(_DocumentMedia):
    """An animation: a GIF, or a silent video Telegram plays as one.

    A file Telegram marks as animated is an animation even when it is also
    a video.

    Attributes:
        file_id (str): An id for the file, to download it or send it again.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        file_name (str): The file's original name. ``None`` when it was sent
            without one.
        mime_type (str): The file's MIME type.
        file_size (int): The size of the file, in bytes.
        date (datetime): When the file was uploaded, in local time.
        thumbs (list[Thumbnail]): Preview images of the file. ``None`` when it
            has none.
        duration (int): The length of the animation, in seconds; ``0`` when
            unknown.
        width (int): The width, in pixels.
        height (int): The height, in pixels.
    """

    def __init__(self, *, duration=0, width=0, height=0, **kwargs) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        self.width = width
        self.height = height

    def json(self) -> dict[str, Any]:
        """Return this animation as a plain dict.

        Returns:
            The attributes, keyed by name: ``date`` as a Unix timestamp,
            ``thumbs`` as a list of dicts.
        """
        out = super().json()
        out.update({"duration": self.duration, "width": self.width, "height": self.height})
        return out


class Audio(_DocumentMedia):
    """An audio file, such as a song (voice notes are :class:`Voice`).

    Attributes:
        file_id (str): An id for the file, to download it or send it again.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        file_name (str): The file's original name. ``None`` when it was sent
            without one.
        mime_type (str): The file's MIME type.
        file_size (int): The size of the file, in bytes.
        date (datetime): When the file was uploaded, in local time.
        thumbs (list[Thumbnail]): Preview images of the file. ``None`` when it
            has none.
        duration (int): The length of the audio, in seconds; ``0`` when
            unknown.
        performer (str): The performer, from the file's metadata. ``None``
            when unknown.
        title (str): The track's title, from the file's metadata. ``None``
            when unknown.
    """

    def __init__(self, *, duration=0, performer=None, title=None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        self.performer = performer
        self.title = title

    def json(self) -> dict[str, Any]:
        """Return this audio file as a plain dict.

        Returns:
            The attributes, keyed by name: ``date`` as a Unix timestamp,
            ``thumbs`` as a list of dicts.
        """
        out = super().json()
        out.update({"duration": self.duration, "performer": self.performer, "title": self.title})
        return out


class Voice(_DocumentMedia):
    """A voice note.

    Attributes:
        file_id (str): An id for the file, to download it or send it again.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        file_name (str): The file's original name. ``None`` when it was sent
            without one.
        mime_type (str): The file's MIME type.
        file_size (int): The size of the file, in bytes.
        date (datetime): When the file was uploaded, in local time.
        thumbs (list[Thumbnail]): Preview images of the file. ``None`` when it
            has none.
        duration (int): The length of the voice note, in seconds; ``0`` when
            unknown.
        waveform (bytes): The waveform Telegram draws for the voice note.
            ``None`` when it has none.
    """

    def __init__(self, *, duration=0, waveform=None, **kwargs) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        # the native core ships the waveform bytes URL-safe base64-encoded
        if isinstance(waveform, str):
            waveform = base64.urlsafe_b64decode(waveform + "=" * (-len(waveform) % 4))
        self.waveform: bytes | None = waveform

    def json(self) -> dict[str, Any]:
        """Return this voice note as a plain dict.

        Returns:
            The attributes, keyed by name: ``date`` as a Unix timestamp,
            ``thumbs`` as a list of dicts and ``waveform`` as URL-safe base64 text.
        """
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
    """A round video note.

    Attributes:
        file_id (str): An id for the file, to download it or send it again.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        file_name (str): The file's original name. ``None`` when it was sent
            without one.
        mime_type (str): The file's MIME type.
        file_size (int): The size of the file, in bytes.
        date (datetime): When the file was uploaded, in local time.
        thumbs (list[Thumbnail]): Preview images of the file. ``None`` when it
            has none.
        duration (int): The length of the video note, in seconds; ``0`` when
            unknown.
        length (int): The video's width and height, in pixels (it is
            square).
    """

    def __init__(self, *, duration=0, length=0, **kwargs) -> None:
        super().__init__(**kwargs)
        self.duration = int(duration or 0)
        self.length = length

    def json(self) -> dict[str, Any]:
        """Return this video note as a plain dict.

        Returns:
            The attributes, keyed by name: ``date`` as a Unix timestamp,
            ``thumbs`` as a list of dicts.
        """
        out = super().json()
        out.update({"duration": self.duration, "length": self.length})
        return out


class Sticker(_DocumentMedia):
    """A sticker: a static image, an animated (Lottie) sticker or a video
    sticker.

    Attributes:
        file_id (str): An id for the file, to download it or send it again.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        file_name (str): The file's original name. ``None`` when it was sent
            without one.
        mime_type (str): The file's MIME type.
        file_size (int): The size of the file, in bytes.
        date (datetime): When the file was uploaded, in local time.
        thumbs (list[Thumbnail]): Preview images of the file. ``None`` when it
            has none.
        width (int): The width, in pixels: the image's size when the file
            gives it, else the video's, else ``512``.
        height (int): The height, in pixels, found the same way as ``width``.
        is_animated (bool): Whether it is an animated sticker (a ``.tgs``
            file, MIME type ``application/x-tgsticker``).
        is_video (bool): Whether it is a video sticker (MIME type
            ``video/webm``).
        emoji (str): The emoji the sticker stands for. ``None`` when it has
            none.
        set_name (str): The short name of the sticker's set. When only the
            set's id is known, the name is looked up (and cached) as the
            message holding the sticker is parsed. ``None`` for a sticker
            with no set, or one whose set Telegram no longer knows.
        custom_emoji_id (int): For a custom emoji, its id: the one
            :attr:`~oxigram.types.MessageEntity.custom_emoji_id` carries.
            ``None`` for a regular sticker. New in oxigram, past Pyrogram
            2.0.106.

    Args:
        set_id: The set's id and access hash, which ``set_name`` is looked up
            from. Kept private, not as an attribute.
    """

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
        custom_emoji_id: int | None = None,
        **kwargs,
    ) -> None:
        super().__init__(**kwargs)
        self.width = width
        self.height = height
        self.is_animated = bool(is_animated)
        self.is_video = bool(is_video)
        self.emoji = emoji
        self.set_name = set_name
        self.custom_emoji_id = custom_emoji_id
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
        """Return this sticker as a plain dict.

        Returns:
            The attributes, keyed by name: ``date`` as a Unix timestamp,
            ``thumbs`` as a list of dicts.
        """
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
    """A file of any other kind: every document that isn't one of the more
    specific media types.

    Attributes:
        file_id (str): An id for the file, to download it or send it again.
        file_unique_id (str): An id that stays the same for this file across
            accounts and over time, to tell files apart. It can't be used to
            download or send the file.
        file_name (str): The file's original name. ``None`` when it was sent
            without one.
        mime_type (str): The file's MIME type.
        file_size (int): The size of the file, in bytes.
        date (datetime): When the file was uploaded, in local time.
        thumbs (list[Thumbnail]): Preview images of the file. ``None`` when it
            has none.
    """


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
    "VideoQuality",
    "Voice",
]
