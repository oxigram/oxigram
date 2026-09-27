"""Auth-flow types: the login-code reply and the sign-up terms (M3)."""

from __future__ import annotations

from typing import Any


class SentCode:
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
        self.type = type
        self.next_type = next_type
        self.timeout = timeout

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> SentCode | None:
        if data is None:
            return None
        return cls(**data)

    def __repr__(self) -> str:
        return f"SentCode(type={self.type!r}, timeout={self.timeout!r})"


class TermsOfService:
    """The terms a new account must accept (Pyrogram's sign-up return value)."""

    def __init__(self, *, id: str | None = None, text: str | None = None, **_extra: Any) -> None:
        self.id = id
        self.text = text

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> TermsOfService | None:
        if data is None:
            return None
        return cls(**data)

    def __repr__(self) -> str:
        return f"TermsOfService(id={self.id!r})"


__all__ = ["SentCode", "TermsOfService"]
