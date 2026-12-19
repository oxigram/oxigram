from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import ChatMemberStatus
from ..utils import timestamp_to_datetime
from .object import Object
from .update import Update

if TYPE_CHECKING:
    from datetime import datetime

    from ..client import Client
    from .chat import Chat
    from .invite_link import ChatInviteLink
    from .user import User


class ChatMember(Object):
    """A chat member: status, user (or, for a banned chat, ``chat``), admin
    privileges or restrictions, and who invited, promoted or restricted
    them, when."""

    def __init__(
        self,
        status: str | None = None,
        user: dict[str, Any] | None = None,
        privileges: dict[str, Any] | None = None,
        banned_rights: dict[str, Any] | None = None,
        chat: dict[str, Any] | None = None,
        joined_date: int | None = None,
        custom_title: str | None = None,
        until_date: int | None = None,
        invited_by: dict[str, Any] | None = None,
        promoted_by: dict[str, Any] | None = None,
        restricted_by: dict[str, Any] | None = None,
        is_member: bool | None = None,
        can_be_edited: bool | None = None,
        permissions: dict[str, Any] | None = None,
        **_extra: Any,
    ) -> None:
        from .chat import Chat, ChatPermissions, ChatPrivileges
        from .user import User

        self._user_data = user or {}
        self.status: ChatMemberStatus | None = (
            ChatMemberStatus(status) if status is not None else None
        )
        self.chat: Chat | None = Chat._from_dict(chat)
        self.joined_date = timestamp_to_datetime(joined_date)
        self.custom_title = custom_title
        self.until_date = timestamp_to_datetime(until_date)
        self.invited_by: User | None = User._from_dict(invited_by)
        self.promoted_by: User | None = User._from_dict(promoted_by)
        self.restricted_by: User | None = User._from_dict(restricted_by)
        self.is_member = is_member
        self.can_be_edited = can_be_edited
        self.privileges: ChatPrivileges | None = (
            ChatPrivileges._from_dict(privileges) if privileges else None
        )
        self.permissions: ChatPermissions | None = (
            ChatPermissions._from_dict(permissions) if permissions else None
        )
        # oxigram's earlier name for `permissions`
        self.banned_rights: ChatPermissions | None = (
            ChatPermissions._from_dict(banned_rights) if banned_rights else self.permissions
        )
        # filled lazily by the `user` property
        self._user: User | None = None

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
