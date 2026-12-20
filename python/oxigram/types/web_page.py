"""Link-preview message media: Pyrogram's ``WebPage``."""

from __future__ import annotations

from typing import Any

from ._from_dict import FromDict
from .media import Animation, Audio, Document, Video
from .photo import Photo


class WebPage(FromDict):
    """The link preview a message shows (``Message.web_page``).

    The page's media, if it has any, lands in one of ``photo``,
    ``animation``, ``audio``, ``document`` and ``video``.

    Attributes:
        id (str): The preview's id.
        url (str): The page's full URL.
        display_url (str): The URL as the preview shows it.
        type (str): What kind of page it is, such as ``"article"``,
            ``"photo"`` or ``"video"``.
        site_name (str): The name of the site.
        title (str): The page's title.
        description (str): The page's description.
        embed_url (str): The URL of an embeddable player for the page's
            media.
        embed_type (str): The type of the embeddable content.
        embed_width (int): The width of the embeddable player.
        embed_height (int): The height of the embeddable player.
        duration (int): How long the page's media plays, in seconds.
        author (str): The page's author.
        photo (Photo): The page's photo.
        animation (Animation): The page's animation.
        audio (Audio): The page's audio, voice notes included.
        document (Document): The page's file, when it is none of the other
            kinds.
        video (Video): The page's video, video notes included.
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
