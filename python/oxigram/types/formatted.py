"""Strings that remember their formatting: Pyrogram's ``Str``, the type of
``Message.text`` and ``Message.caption``, and ``Link``, the type of
``User.mention``."""

from __future__ import annotations

import html
from typing import TYPE_CHECKING, Any

from .._compat import is_legacy
from ..enums import ParseMode
from ..parser import Parser, add_surrogates, escape_markdown, remove_surrogates

if TYPE_CHECKING:
    from ..client import Client
    from .message_entity import MessageEntity


class Str(str):
    """A message's text or caption: a ``str`` that also knows its formatting.

    ``Message.text`` and ``Message.caption`` are of this type. It compares,
    prints and concatenates like any string, and adds the entities it came
    with and their markup form (:attr:`html`, :attr:`markdown`). Indexing
    and slicing count UTF-16 code units, as Telegram's entity offsets do,
    so ``text[e.offset:e.offset + e.length]`` is an entity's text.

    Attributes:
        entities (list[MessageEntity]): The text's formatting. ``None`` when
            it has none.

    Example:
        ```python
        from oxigram import enums

        @app.on_message()
        async def echo(client, message):
            if message.text:
                await message.reply_text(message.text.html, parse_mode=enums.ParseMode.HTML)
        ```
    """

    entities: list[MessageEntity] | None
    # False writes Pyrogram's markup, which does not always read back as is
    _extended: bool = False

    def __init__(self, *args: Any) -> None:
        super().__init__()
        self.entities = None

    def init(self, entities: list[MessageEntity] | None) -> Str:
        """Attach entities to this string.

        Args:
            entities: The formatting to attach, or ``None`` for none.

        Returns:
            This same string, for chaining.
        """
        self.entities = entities
        return self

    @classmethod
    def _received(
        cls, client: Client | None, text: str, entities: list[MessageEntity] | None
    ) -> Str:
        """A text from Telegram, whose markup is written as ``client`` reads it."""
        received = cls(text).init(entities or [])
        received._extended = not is_legacy(client)
        return received

    @property
    def markdown(self) -> str:
        """The text with its entities written as Markdown, in Pyrogram's dialect.
        In a received message block quotes are lines that start with ``> ``
        (``**> `` for an expandable one), on lines of their own; the shims
        keep Pyrogram's output, which writes them as code. Nothing is
        escaped: use :attr:`html` for text that may hold markup itself."""
        return Parser.unparse(self, self.entities, False, self._extended)

    @property
    def html(self) -> str:
        """The text with its entities written as HTML. In a received message
        everything else is escaped, so sending it with
        :attr:`~oxigram.enums.ParseMode.HTML` gives the same text back (the
        shims keep Pyrogram's output, which escapes only part of it)."""
        return Parser.unparse(self, self.entities, True, self._extended)

    def __getitem__(self, item: Any) -> str:  # type: ignore[override]
        return remove_surrogates(add_surrogates(self)[item])


class Link(str):
    """A link written as markup: a ``str`` that remembers its URL and text.

    It reads ``<a href=URL>text</a>``, or ``[text](URL)`` when its style is
    :attr:`~oxigram.enums.ParseMode.MARKDOWN`. :attr:`User.mention
    <oxigram.types.User.mention>` is one. Calling it writes the same link
    with other text, in another style, or both: ``link("you")``,
    ``link(style=ParseMode.MARKDOWN)``.

    Attributes:
        url (str): The link's target.
        text (str): The link's text, before escaping.
        style (ParseMode): The markup the link is written in. Anything but
            :attr:`~oxigram.enums.ParseMode.MARKDOWN` (``None`` included)
            means HTML.
    """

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
        """Write a link as markup.

        Args:
            url: The link's target.
            text: The link's text, shown as it is: in both styles it is
                HTML-escaped, and what would be Markdown in it is written as
                character references (``&#42;&#42;`` for ``**``).
            style: :attr:`~oxigram.enums.ParseMode.MARKDOWN` for a Markdown
                link; anything else gives an HTML link.

        Returns:
            The link as an HTML or Markdown string.
        """
        template = Link.MARKDOWN if style == ParseMode.MARKDOWN else Link.HTML
        return template.format(url=url, text=escape_markdown(html.escape(text)))

    def __call__(self, other: str | None = None, *, style: ParseMode | None = None) -> str:
        return Link.format(self.url, other or self.text, style or self.style)

    def __getnewargs__(self) -> tuple[str, str, ParseMode | None]:  # type: ignore[override]
        return self.url, self.text, self.style


__all__ = ["Link", "Str"]
