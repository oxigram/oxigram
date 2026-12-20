"""Auth-flow types: the login-code reply and the sign-up terms."""

from __future__ import annotations

from typing import Any

from ..enums import NextCodeType, SentCodeType
from ._from_dict import FromDict
from .message_entity import MessageEntity


class SentCode(FromDict):
    """How Telegram sent a login code.

    Returned by :meth:`Client.send_code` and :meth:`Client.resend_code`.

    Attributes:
        phone_code_hash (str): The id of this login attempt; pass it to
            :meth:`Client.sign_in` (and :meth:`Client.resend_code`).
        type (SentCodeType): How the code was delivered.
        next_type (NextCodeType): How :meth:`Client.resend_code` would
            deliver the next code. ``None`` when there is no other way.
        timeout (int): How many seconds to wait before asking for the next
            code, if Telegram set a wait.

    Example:
        ```python
        sent = await app.send_code("+15551234567")
        await app.sign_in("+15551234567", sent.phone_code_hash, input("Code: "))
        ```
    """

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
    """The terms of service a new account must accept.

    :meth:`Client.sign_in` returns them when no account uses the phone
    number yet.

    Attributes:
        id (str): The terms' id, for :meth:`Client.accept_terms_of_service`.
        text (str): The terms' text.
        entities (list[MessageEntity]): The formatting of ``text``. ``None``
            when it has none.
    """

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
