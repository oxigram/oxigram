"""Invite links and the people who use them."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client
    from .chat import Chat


def _user(data: dict[str, Any] | User | None) -> User | None:
    return User._from_dict(data) if isinstance(data, dict) else data


def _date(value: int | datetime | None) -> datetime | None:
    return timestamp_to_datetime(value) if isinstance(value, int) else value


class ChatInviteLink(Object):
    """An invite link of a chat; ``is_primary`` marks the chat's permanent
    one."""

    def __init__(
        self,
        *,
        invite_link: str,
        date: int | datetime | None = None,
        is_primary: bool | None = None,
        is_revoked: bool | None = None,
        creator: dict[str, Any] | User | None = None,
        name: str | None = None,
        creates_join_request: bool | None = None,
        start_date: int | datetime | None = None,
        expire_date: int | datetime | None = None,
        member_limit: int | None = None,
        member_count: int | None = None,
        pending_join_request_count: int | None = None,
        **_extra: Any,
    ) -> None:
        self.invite_link = invite_link
        self.date = _date(date)
        self.is_primary = is_primary
        self.is_revoked = is_revoked
        self.creator = _user(creator)
        self.name = name
        self.creates_join_request = creates_join_request
        self.start_date = _date(start_date)
        self.expire_date = _date(expire_date)
        self.member_limit = member_limit
        self.member_count = member_count
        self.pending_join_request_count = pending_join_request_count

    def __repr__(self) -> str:
        return f"ChatInviteLink(invite_link={self.invite_link!r})"


class ChatJoiner(Object):
    """A user who joined a chat by an invite link, or (``pending``) asked to."""

    def __init__(
        self,
        *,
        user: dict[str, Any] | User | None = None,
        date: int | datetime | None = None,
        bio: str | None = None,
        pending: bool | None = None,
        approved_by: dict[str, Any] | User | None = None,
        **_extra: Any,
    ) -> None:
        self.user = _user(user)
        self.date = _date(date)
        self.bio = bio
        self.pending = pending
        self.approved_by = _user(approved_by)

    def __repr__(self) -> str:
        return f"ChatJoiner(user={self.user!r}, pending={self.pending!r})"


class ChatAdminWithInviteLinks(Object):
    """An administrator and how many invite links they made."""

    def __init__(
        self,
        *,
        admin: dict[str, Any] | User | None = None,
        chat_invite_links_count: int = 0,
        revoked_chat_invite_links_count: int | None = None,
        **_extra: Any,
    ) -> None:
        self.admin = _user(admin)
        self.chat_invite_links_count = chat_invite_links_count
        self.revoked_chat_invite_links_count = revoked_chat_invite_links_count

    def __repr__(self) -> str:
        return f"ChatAdminWithInviteLinks(admin={self.admin!r})"


class InviteLinkImporter(Object):
    """A user who joined by an invite link, and when."""

    def __init__(self, *, date: int | datetime | None = None, user: User | None = None) -> None:
        self.date = _date(date)
        self.user = user

    def __repr__(self) -> str:
        return f"InviteLinkImporter(user={self.user!r})"


class ChatJoinRequest(Object):
    """A user's request to join a chat the bot administers; approve or
    decline it with the bound methods."""

    def __init__(
        self,
        *,
        chat: Chat,
        from_user: User,
        date: datetime | None = None,
        bio: str | None = None,
        invite_link: ChatInviteLink | None = None,
        client: Client | None = None,
    ) -> None:
        self.chat = chat
        self.from_user = from_user
        self.date = date
        self.bio = bio
        self.invite_link = invite_link
        self._client = client

    def _ids(self) -> tuple[Client, int, int]:
        if self._client is None or self.chat.id is None or self.from_user.id is None:
            raise ConnectionError("this ChatJoinRequest is not bound to a client")
        return self._client, self.chat.id, self.from_user.id

    async def approve(self) -> bool:
        """Let the user in."""
        client, chat_id, user_id = self._ids()
        return await client.approve_chat_join_request(chat_id, user_id)

    async def decline(self) -> bool:
        """Turn the user away."""
        client, chat_id, user_id = self._ids()
        return await client.decline_chat_join_request(chat_id, user_id)

    def __repr__(self) -> str:
        return f"ChatJoinRequest(chat={self.chat!r}, from_user={self.from_user!r})"
