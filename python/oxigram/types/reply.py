"""Reply targets past Pyrogram 2.0.106: `ReplyParameters` for sends, and
the `TextQuote` a received reply carries."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .message_entity import MessageEntity
from .object import Object
from .rich_text import RichText, _parse_rich_text

if TYPE_CHECKING:
    from ..client import Client
    from ..enums import ParseMode


class ReplyParameters(Object):
    """What a sent message replies to, when ``reply_to_message_id`` is not enough.

    Pass one as the ``reply_parameters`` of the send methods to reply to a
    message in another chat, or to quote part of it. It can't be combined
    with ``reply_to_message_id``. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        message_id (int): The id of the message to reply to. May be left out
            when ``ephemeral_message_id`` is given.
        chat_id (int | str): The chat the message is in, when it isn't the
            chat sent to: a numeric chat id or a username (with or without
            ``@``).
        quote (str): The part of the message's text or caption to quote,
            exactly as it appears there.
        quote_parse_mode (ParseMode): How to parse ``quote``. Unlike message
            text, it is plain text unless a mode is given.
        quote_entities (list[MessageEntity]): Formatting entities for
            ``quote``, instead of parsing it.
        quote_position (int): Where the quote starts in the message, in
            UTF-16 code units.
        ephemeral_message_id (int): The ephemeral message to reply to instead,
            by its :attr:`~oxigram.types.Message.ephemeral_message_id`.
        quote_rich_texts (list[str | list | RichText]): The part of a rich
            message (:class:`~oxigram.types.RichMessage`) to quote, as its rich
            texts, instead of ``quote``. New in oxigram, past Pyrogram 2.0.106.

    Example:
        ```python
        from oxigram.types import ReplyParameters

        await app.send_message(
            chat_id,
            "Agreed",
            reply_parameters=ReplyParameters(message.id, quote="this part"),
        )
        ```
    """

    def __init__(
        self,
        message_id: int | None = None,
        chat_id: int | str | None = None,
        quote: str | None = None,
        quote_parse_mode: ParseMode | None = None,
        quote_entities: list[MessageEntity] | None = None,
        quote_position: int | None = None,
        *,
        ephemeral_message_id: int | None = None,
        quote_rich_texts: list[str | list[Any] | RichText] | None = None,
    ) -> None:
        self.message_id = message_id
        self.ephemeral_message_id = ephemeral_message_id
        self.quote_rich_texts = quote_rich_texts
        self.chat_id = chat_id
        self.quote = quote
        self.quote_parse_mode = quote_parse_mode
        self.quote_entities = quote_entities
        self.quote_position = quote_position


class TextQuote(Object):
    """The part of the replied-to message a reply quotes (``Message.quote``).

    Attributes:
        text (str): The quoted text.
        entities (list[MessageEntity]): The formatting of the quoted text.
            ``None`` when it has none.
        position (int): Where the quote starts in the replied-to message, in
            UTF-16 code units.
        is_manual (bool): ``True`` when the sender picked the quote, ``False``
            when Telegram added it.
        rich_texts (list[str | list | RichText]): For a quote of a rich message
            (:class:`~oxigram.types.RichMessage`), the quoted rich texts.
            ``None`` otherwise. New in oxigram, past Pyrogram 2.0.106.
    """

    def __init__(
        self,
        *,
        text: str,
        entities: list[MessageEntity] | None = None,
        position: int | None = None,
        is_manual: bool | None = None,
        rich_texts: list[str | list[Any] | RichText] | None = None,
    ) -> None:
        self.text = text
        self.entities = entities
        self.position = position
        self.is_manual = is_manual
        self.rich_texts = rich_texts

    @classmethod
    def _from_dict(
        cls, data: dict[str, Any] | None, client: Client | None = None
    ) -> TextQuote | None:
        if not data:
            return None
        rich_texts = data.get("rich_texts")
        return cls(
            text=data.get("text") or "",
            entities=[MessageEntity(**entity) for entity in data.get("entities") or []] or None,
            position=data.get("position"),
            is_manual=data.get("is_manual"),
            rich_texts=None
            if rich_texts is None
            else [_parse_rich_text(client, text) for text in rich_texts],
        )
