"""Message entities (Pyrogram's ``types.MessageEntity`` subset).

Instances are built from the schema's entity dicts (received messages) or by
hand (the ``entities=`` argument of the send methods, which overrides the
parse mode — Pyrogram's contract).
"""

from __future__ import annotations

from typing import Any


class MessageEntity:
    """One formatted span of a message.

    ``offset`` and ``length`` are UTF-16 code units, Telegram's convention.
    """

    def __init__(
        self,
        type: str | None = None,
        offset: int = 0,
        length: int = 0,
        url: str | None = None,
        language: str | None = None,
        user_id: int | None = None,
        custom_emoji_id: int | None = None,
        **_extra: Any,
    ) -> None:
        self.type = type
        self.offset = offset
        self.length = length
        self.url = url
        self.language = language
        self.user_id = user_id
        self.custom_emoji_id = custom_emoji_id

    # -- construction ---------------------------------------------------------

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> MessageEntity | None:
        if data is None:
            return None
        return cls(**data)

    def _to_native_dict(self) -> dict[str, Any]:
        """The schema form the native layer's entity JSON expects."""
        entity_type = getattr(self.type, "value", self.type)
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
        return out

    def json(self) -> dict[str, Any]:
        return self._to_native_dict()

    def __repr__(self) -> str:
        return f"MessageEntity(type={self.type!r}, offset={self.offset!r}, length={self.length!r})"


__all__ = ["MessageEntity"]
