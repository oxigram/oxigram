"""Auth-flow types: the login-code reply and the sign-up terms."""

from __future__ import annotations

from typing import Any

from ..enums import NextCodeType, SentCodeType
from ._from_dict import FromDict
from .message_entity import MessageEntity


class SentCode(FromDict):
    """The reply of `Client.send_code` (Pyrogram's ``types.SentCode``)."""

    def __init__(
        self,
        *,
        phone_code_hash: str | None = None,
        type: Any | None = None,
        next_type: Any | None = None,
        timeout: int | None = None,
        **_extra: Any,
    ) -> None:
        self.phone_code_hash = phone_code_hash
        self.type = SentCodeType(type) if isinstance(type, str) else type
        self.next_type = NextCodeType(next_type) if isinstance(next_type, str) else next_type
        self.timeout = timeout

    def __repr__(self) -> str:
        return f"SentCode(type={self.type!r}, timeout={self.timeout!r})"


class TermsOfService(FromDict):
    """The terms a new account must accept (Pyrogram's sign-up return value)."""

    def __init__(
        self,
        *,
        id: str | None = None,
        text: str | None = None,
        entities: list[dict[str, Any]] | list[MessageEntity] | None = None,
        **_extra: Any,
    ) -> None:
        self.id = id
        self.text = text
        self.entities: list[MessageEntity] | None = (
            [e if isinstance(e, MessageEntity) else MessageEntity(**e) for e in entities]
            if entities
            else None
        )

    def __repr__(self) -> str:
        return f"TermsOfService(id={self.id!r})"


__all__ = ["SentCode", "TermsOfService"]
