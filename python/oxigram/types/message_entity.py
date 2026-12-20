"""Message entities (Pyrogram's ``types.MessageEntity`` subset).

Instances are built from received messages, or by hand for the
``entities=`` argument of the send methods, which overrides the parse mode
as in Pyrogram.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import MessageEntityType
from ._from_dict import FromDict

if TYPE_CHECKING:
    from .user import User


class MessageEntity(FromDict):
    """One formatted span of a message's text or caption.

    Received messages carry them in ``Message.entities`` and
    ``Message.caption_entities``; build them by hand to pass as the
    ``entities`` of a send method instead of a parse mode. Clients of the
    ``pyrogram`` and ``hydrogram`` shims never see the kinds Pyrogram
    2.0.106 didn't know: an expandable blockquote arrives as a plain
    blockquote, and ``date_time`` and ``ton_address`` entities are dropped.

    Attributes:
        type (MessageEntityType): What kind of formatting the span has. A
            kind oxigram doesn't know becomes
            :attr:`~oxigram.enums.MessageEntityType.UNKNOWN`.
        offset (int): Where the span starts, in UTF-16 code units (Telegram's
            convention).
        length (int): How long the span is, in UTF-16 code units.
        url (str): The URL a ``text_link`` opens.
        user (User): The user a ``text_mention`` names. Passing ``user_id``
            instead fills it with a ``User`` that has only that id.
        language (str): The programming language of a ``pre`` block, if
            given.
        custom_emoji_id (int): The id of a ``custom_emoji``'s emoji.
        user_id (int): The id of ``user``, for a ``text_mention``.
        unix_time (int): The moment a ``date_time`` entity shows, as a unix
            time. Keyword-only.
        date_time_format (str): How a ``date_time`` entity shows
            ``unix_time``: ``r`` for relative time, or any of ``w`` (day of
            the week), ``d`` / ``D`` (short or long date) and ``t`` / ``T``
            (short or long time), in that order. Empty shows the text as it
            is. Keyword-only.

    Example:
        ```python
        from oxigram import enums
        from oxigram.types import MessageEntity

        await app.send_message(
            chat_id,
            "Hello world",
            entities=[MessageEntity(type=enums.MessageEntityType.BOLD, offset=6, length=5)],
        )
        ```
    """

    def __init__(
        self,
        type: MessageEntityType | str | None = None,
        offset: int = 0,
        length: int = 0,
        url: str | None = None,
        user: User | None = None,
        language: str | None = None,
        custom_emoji_id: int | None = None,
        user_id: int | None = None,
        *,
        unix_time: int | None = None,
        date_time_format: str | None = None,
        **_extra: Any,
    ) -> None:
        if isinstance(type, str) and not isinstance(type, MessageEntityType):
            try:
                type = MessageEntityType(type)
            except ValueError:
                type = MessageEntityType.UNKNOWN
        self.type = type
        self.offset = offset
        self.length = length
        self.url = url
        self.language = language
        self.custom_emoji_id = custom_emoji_id
        self.unix_time = unix_time
        self.date_time_format = date_time_format
        if user is None and user_id is not None:
            from .user import User

            user = User(id=user_id)
        self.user = user

    @property
    def user_id(self) -> int | None:
        """The id of ``user``, or ``None`` when the entity names no user."""
        return self.user.id if self.user is not None else None

    # -- construction ---------------------------------------------------------

    def _to_native_dict(self) -> dict[str, Any]:
        """The schema form the native layer's entity JSON expects."""
        entity_type = self.type.value if self.type is not None else None
        out: dict[str, Any] = {
            "type": entity_type,
            "offset": self.offset,
            "length": self.length,
        }
        if self.url is not None:
            out["url"] = self.url
        if self.language is not None:
            out["language"] = self.language
        if self.user_id is not None:
            out["user_id"] = self.user_id
        if self.custom_emoji_id is not None:
            out["custom_emoji_id"] = self.custom_emoji_id
        if self.unix_time is not None:
            out["unix_time"] = self.unix_time
            out["date_time_format"] = self.date_time_format or ""
        return out

    def json(self) -> dict[str, Any]:
        """This entity as a plain dict.

        Returns:
            A dict with ``type`` (as its string value), ``offset`` and
            ``length``, plus whichever of ``url``, ``language``,
            ``user_id``, ``custom_emoji_id``, ``unix_time`` and
            ``date_time_format`` are set.
        """
        return self._to_native_dict()

    def __repr__(self) -> str:
        return f"MessageEntity(type={self.type!r}, offset={self.offset!r}, length={self.length!r})"


__all__ = ["MessageEntity"]
