from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import ChatMemberStatus

if TYPE_CHECKING:
    from .user import User


class ChatMember:
    """A chat member: status, user, admin privileges and restriction state."""

    def __init__(
        self,
        status: str | None = None,
        user: dict[str, Any] | None = None,
        privileges: dict[str, Any] | None = None,
        banned_rights: dict[str, Any] | None = None,
        **_extra: Any,
    ) -> None:
        from .chat import ChatPermissions, ChatPrivileges

        self._user_data = user or {}
        self.privileges: ChatPrivileges | None = (
            ChatPrivileges._from_dict(privileges) if privileges else None
        )
        self.banned_rights: ChatPermissions | None = (
            ChatPermissions._from_dict(banned_rights) if banned_rights else None
        )
        self.status: ChatMemberStatus | None = (
            ChatMemberStatus(status) if status is not None else None
        )
        # filled lazily by the `user` property (avoids an import cycle)
        self._user: User | None = None
        self.__dict__.update(_extra)

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> ChatMember:
        return cls(**data)

    @property
    def user(self) -> User:
        from .user import User

        if self._user is None:
            self._user = User._from_dict(self._user_data) or User()
        return self._user

    def json(self) -> dict[str, Any]:
        return {
            "status": self.status.value if self.status else None,
            "user": self._user_data,
            "privileges": self.privileges._to_dict() if self.privileges else None,
        }

    def __repr__(self) -> str:
        return f"ChatMember(status={self.status!r}, user_id={self.user.id!r})"
