from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import ChatMemberStatus
from ..utils import timestamp_to_datetime
from .update import Update

if TYPE_CHECKING:
    from datetime import datetime

    from ..client import Client
    from .chat import Chat
    from .invite_link import ChatInviteLink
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


class ChatMemberUpdated(Update):
    """A member's change in a group or channel: joining, leaving, a ban, a
    promotion. ``old_chat_member``/``new_chat_member`` are ``None`` when the
    user was not (or is no longer) in the chat."""

    def __init__(
        self,
        *,
        chat: Chat | None = None,
        from_user: User | None = None,
        date: datetime | None = None,
        old_chat_member: ChatMember | None = None,
        new_chat_member: ChatMember | None = None,
        invite_link: ChatInviteLink | None = None,
        client: Client | None = None,
    ) -> None:
        self.chat = chat
        self.from_user = from_user
        self.date = date
        self.old_chat_member = old_chat_member
        self.new_chat_member = new_chat_member
        self.invite_link = invite_link
        self._client = client

    @classmethod
    def _parse(cls, client: Client, data: dict[str, Any]) -> ChatMemberUpdated:
        from .chat import Chat
        from .invite_link import ChatInviteLink
        from .user import User

        def member(value: dict[str, Any] | None) -> ChatMember | None:
            return ChatMember._from_dict(value) if value else None

        chat = Chat._from_dict(data.get("chat"))
        return cls(
            chat=chat._bind(client) if chat else None,
            from_user=User._parse(client, data.get("from_user")),
            date=timestamp_to_datetime(data.get("date")),
            old_chat_member=member(data.get("old_chat_member")),
            new_chat_member=member(data.get("new_chat_member")),
            invite_link=(
                ChatInviteLink(**data["invite_link"]) if data.get("invite_link") else None
            ),
            client=client,
        )

    def __repr__(self) -> str:
        return f"ChatMemberUpdated(chat={self.chat!r}, from_user={self.from_user!r})"
