"""Link-preview message media: Pyrogram's ``WebPage``."""

from __future__ import annotations

from typing import Any

from ._from_dict import FromDict
from .media import Animation, Audio, Document, Video
from .photo import Photo


class WebPage(FromDict):
    """A link preview.

    Parameters:
        id (``str``): Unique identifier of the page.
        url (``str``): Full URL of the page.
        display_url (``str``): Display URL of the page.
        type (``str``, *optional*): Preview kind ("article", "photo", "video", …).
        site_name, title, description, author (``str``, *optional*)
        embed_url, embed_type (``str``, *optional*)
        embed_width, embed_height, duration (``int``, *optional*)
    """

    def __init__(
        self,
        *,
        id: str | None = None,
        url: str | None = None,
        display_url: str | None = None,
        type: str | None = None,
        site_name: str | None = None,
        title: str | None = None,
        description: str | None = None,
        embed_url: str | None = None,
        embed_type: str | None = None,
        embed_width: int | None = None,
        embed_height: int | None = None,
        duration: int | None = None,
        author: str | None = None,
        photo: dict[str, Any] | None = None,
        animation: dict[str, Any] | None = None,
        audio: dict[str, Any] | None = None,
        document: dict[str, Any] | None = None,
        video: dict[str, Any] | None = None,
        **_extra: Any,
    ) -> None:
        self.id = id
        self.url = url
        self.display_url = display_url
        self.type = type
        self.site_name = site_name
        self.title = title
        self.description = description
        self.embed_url = embed_url
        self.embed_type = embed_type
        self.embed_width = embed_width
        self.embed_height = embed_height
        self.duration = duration
        self.author = author
        self.photo = Photo._from_dict(photo)
        self.animation = Animation(**animation) if animation else None
        self.audio = Audio(**audio) if audio else None
        self.document = Document(**document) if document else None
        self.video = Video(**video) if video else None

    def __repr__(self) -> str:
        return f"WebPage(url={self.url!r}, title={self.title!r})"


__all__ = ["WebPage"]
