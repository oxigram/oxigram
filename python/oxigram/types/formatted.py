"""Strings that remember their formatting: Pyrogram's ``Str``, the type of
``Message.text`` and ``Message.caption``."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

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


__all__ = ["Str"]
