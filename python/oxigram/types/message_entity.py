"""Message entities (Pyrogram's ``types.MessageEntity`` subset).

Instances are built from the schema's entity dicts (received messages) or by
hand (the ``entities=`` argument of the send methods, which overrides the
parse mode — Pyrogram's contract).
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import MessageEntityType
from ._from_dict import FromDict

if TYPE_CHECKING:
    from .user import User


class MessageEntity(FromDict):
    """One formatted span of a message.

    ``offset`` and ``length`` are UTF-16 code units, Telegram's convention.
    A ``text_mention`` names its user through ``user`` (Pyrogram's field) or
    the bare ``user_id``. A ``date_time`` entity shows ``unix_time`` as its
    ``date_time_format`` says (the Bot API's ``r|w?[dD]?[tT]?``: relative,
    or day of week, short/long date, short/long time; empty shows the text
    as it is).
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
        return self._to_native_dict()

    def __repr__(self) -> str:
        return f"MessageEntity(type={self.type!r}, offset={self.offset!r}, length={self.length!r})"


__all__ = ["MessageEntity"]
