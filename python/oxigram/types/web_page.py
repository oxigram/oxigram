"""Link-preview message media: Pyrogram's ``WebPage``."""

from __future__ import annotations

from typing import Any


class WebPage:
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

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> WebPage | None:
        if data is None:
            return None
        return cls(**data)

    def __repr__(self) -> str:
        return f"WebPage(url={self.url!r}, title={self.title!r})"


__all__ = ["WebPage"]
