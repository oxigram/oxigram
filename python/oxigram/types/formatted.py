"""Strings that remember their formatting: Pyrogram's ``Str``, the type of
``Message.text`` and ``Message.caption``, and ``Link``, the type of
``User.mention``."""

from __future__ import annotations

import html
from typing import TYPE_CHECKING, Any

from ..enums import ParseMode
from ..parser import Parser, add_surrogates, remove_surrogates

if TYPE_CHECKING:
    from .message_entity import MessageEntity


class Str(str):
    """A message's text or caption: a plain ``str`` that also knows its
    entities, can be written back as markup (``.html``, ``.markdown``) and
    is indexed in UTF-16 code units, Telegram's (``text[e.offset:e.offset +
    e.length]`` is an entity's text)."""

    entities: list[MessageEntity] | None

    def __init__(self, *args: Any) -> None:
        super().__init__()
        self.entities = None

    def init(self, entities: list[MessageEntity] | None) -> Str:
        """Attach ``entities`` and return this string."""
        self.entities = entities
        return self

    @property
    def markdown(self) -> str:
        """The text as Pyrogram Markdown."""
        return Parser.unparse(self, self.entities, False)

    @property
    def html(self) -> str:
        """The text as HTML."""
        return Parser.unparse(self, self.entities, True)

    def __getitem__(self, item: Any) -> str:  # type: ignore[override]
        return remove_surrogates(add_surrogates(self)[item])


class Link(str):
    """A link written in a parse mode: ``<a href=URL>text</a>``, or
    ``[text](URL)`` in ``ParseMode.MARKDOWN``. Calling it writes the same
    link with other text or in another mode: ``user.mention("you")``."""

    HTML = "<a href={url}>{text}</a>"
    MARKDOWN = "[{text}]({url})"

    url: str
    text: str
    style: ParseMode | None

    def __new__(cls, url: str, text: str, style: ParseMode | None) -> Link:
        link = super().__new__(cls, cls.format(url, text, style))
        link.url, link.text, link.style = url, text, style
        return link

    @staticmethod
    def format(url: str, text: str, style: ParseMode | None) -> str:  # type: ignore[override]
        """The link as markup; the text is HTML-escaped in both modes."""
        template = Link.MARKDOWN if style == ParseMode.MARKDOWN else Link.HTML
        return template.format(url=url, text=html.escape(text))

    def __call__(self, other: str | None = None, *, style: ParseMode | None = None) -> str:
        return Link.format(self.url, other or self.text, style or self.style)

    def __getnewargs__(self) -> tuple[str, str, ParseMode | None]:  # type: ignore[override]
        return self.url, self.text, self.style


__all__ = ["Link", "Str"]
