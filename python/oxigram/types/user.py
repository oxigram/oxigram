from __future__ import annotations

from typing import Any

from ..enums import ChatType


class User:
    """A Telegram user (Pyrogram-compatible subset)."""

    def __init__(
        self,
        id: int | None = None,
        is_bot: bool | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        username: str | None = None,
        is_self: bool | None = None,
        language_code: str | None = None,
        dc_id: int | None = None,
        is_verified: bool | None = None,
        is_deleted: bool | None = None,
        **_extra: Any,
    ) -> None:
        self.id = id
        self.is_bot = is_bot
        self.first_name = first_name
        self.last_name = last_name
        self.username = username
        self.is_self = bool(is_self)
        self.language_code = language_code
        self.dc_id = dc_id
        self.is_verified = bool(is_verified)
        self.is_deleted = bool(is_deleted)

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> User | None:
        if data is None:
            return None
        return cls(**data)

    @property
    def name(self) -> str:
        """The user's display name (first + last), like Pyrogram's ``User.name``."""
        if not self.first_name:
            return self.last_name or ""
        if self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name

    @property
    def mention(self) -> str:
        """An HTML mention for this user, like Pyrogram's (``mention`` property)."""
        name = self.name or "Deleted Account"
        return f'<a href="tg://user?id={self.id}">{name}</a>'

    def json(self) -> dict[str, Any]:
        """This user as a plain dict."""
        out: dict[str, Any] = {
            "id": self.id,
            "is_bot": self.is_bot,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "username": self.username,
            "language_code": self.language_code,
        }
        if self.dc_id is not None:
            out["dc_id"] = self.dc_id
        return out

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, first_name={self.first_name!r}, username={self.username!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, User) and self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)


def chat_type_of(user: User) -> ChatType:
    """The ChatType a private chat with this user would have (Pyrogram semantics)."""
    return ChatType.BOT if user.is_bot else ChatType.PRIVATE
