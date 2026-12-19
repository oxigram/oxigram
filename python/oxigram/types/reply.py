"""Reply targets past Pyrogram 2.0.106: `ReplyParameters` for sends, and
the `TextQuote` a received reply carries."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .message_entity import MessageEntity
from .object import Object

if TYPE_CHECKING:
    from ..enums import ParseMode


class ReplyParameters(Object):
    """What a sent message replies to (the ``reply_parameters`` of every
    send method).

    Parameters:
        message_id: The message to reply to.
        chat_id: The chat it is in, when that is not the chat sent to.
        quote: The part of the message's text or caption to quote, exactly
            as it appears there.
        quote_parse_mode: How to parse ``quote``; by default it is plain
            text.
        quote_entities: The quote's entities, instead of parsing it.
        quote_position: Where the quote starts in the message, in UTF-16
            code units.
    """

    def __init__(
        self,
        message_id: int,
        chat_id: int | str | None = None,
        quote: str | None = None,
        quote_parse_mode: ParseMode | None = None,
        quote_entities: list[MessageEntity] | None = None,
        quote_position: int | None = None,
    ) -> None:
        self.message_id = message_id
        self.chat_id = chat_id
        self.quote = quote
        self.quote_parse_mode = quote_parse_mode
        self.quote_entities = quote_entities
        self.quote_position = quote_position


class TextQuote(Object):
    """The part of the replied-to message a reply quotes (``Message.quote``).

    ``is_manual`` is True when the sender picked the quote, False when
    Telegram added it.
    """

    def __init__(
        self,
        *,
        text: str,
        entities: list[MessageEntity] | None = None,
        position: int | None = None,
        is_manual: bool | None = None,
    ) -> None:
        self.text = text
        self.entities = entities
        self.position = position
        self.is_manual = is_manual

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> TextQuote | None:
        if not data:
            return None
        return cls(
            text=data.get("text") or "",
            entities=[MessageEntity(**entity) for entity in data.get("entities") or []] or None,
            position=data.get("position"),
            is_manual=data.get("is_manual"),
        )
