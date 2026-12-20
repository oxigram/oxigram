from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .._compat import is_legacy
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
    """A member of a chat: their status, rights, and who added, promoted or restricted them.

    Returned by :meth:`Client.get_chat_member` and
    :meth:`Client.get_chat_members`, and carried by
    :class:`ChatMemberUpdated`. Which fields are set depends on the status
    and on the chat: basic groups report less than supergroups and channels.

    Attributes:
        status (ChatMemberStatus): The member's status: owner, administrator,
            member, restricted, left or banned.
        user (User): The member. A chat banned from a supergroup or channel
            (rather than a user) leaves this an empty ``User`` and sets
            ``chat`` instead.
        privileges (ChatPrivileges): The administrator rights of an owner or
            administrator.
        banned_rights (ChatPermissions): oxigram's earlier name for
            ``permissions``, kept for compatibility; it holds the same rights.
        chat (Chat): The chat that is banned or has left, when the member is a
            chat rather than a user.
        joined_date (datetime): When the member joined.
        custom_title (str): An owner's or administrator's custom title.
        until_date (datetime): When a ban or restriction ends. Past Pyrogram
            2.0.106, for a member who pays a subscription to the chat, when the
            subscription ends (not under the ``pyrogram`` and ``hydrogram``
            shims, where it stays ``None`` as in Pyrogram).
        invited_by (User): Who added the member to the chat.
        promoted_by (User): Who made the member an administrator.
        restricted_by (User): Who banned or restricted the member.
        is_member (bool): For a restricted member, whether they are still in
            the chat.
        can_be_edited (bool): For an administrator, whether the account may
            change their rights.
        permissions (ChatPermissions): What a restricted or banned member may
            still do.
        tag (str): The tag of a member or restricted member: a title shown
            next to their name, as administrators have ``custom_title``. New
            in oxigram, past Pyrogram 2.0.106.
    """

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
        *,
        tag: str | None = None,
        client: Client | None = None,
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
        subscription_until_date = _extra.get("subscription_until_date")
        if subscription_until_date and self.until_date is None and not is_legacy(client):
            # past Pyrogram 2.0.106: when a subscriber's subscription ends
            self.until_date = timestamp_to_datetime(subscription_until_date)
        self.tag = tag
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
    def _from_dict(cls, data: dict[str, Any], client: Client | None = None) -> ChatMember:
        return cls(**data, client=client)

    @property
    def user(self) -> User:
        """The member, as a user (an empty ``User`` when the member is a chat)."""
        from .user import User

        if self._user is None:
            self._user = User._from_dict(self._user_data) or User()
        return self._user

    def json(self) -> dict[str, Any]:
        """A few of this member's fields as a plain dict.

        Returns:
            A dict with ``status`` (as its string value), ``user`` (the
            user's fields as received) and ``privileges`` (each right as a
            bool, or ``None``).
        """
        return {
            "status": self.status.value if self.status else None,
            "user": self._user_data,
            "privileges": self.privileges._to_dict() if self.privileges else None,
        }

    def __repr__(self) -> str:
        return f"ChatMember(status={self.status!r}, user_id={self.user.id!r})"


class ChatMemberUpdated(Update):
    """A change to a member of a group or channel: a join, a departure, a ban or a promotion.

    Handled by :class:`~oxigram.handlers.ChatMemberUpdatedHandler`
    (``@app.on_chat_member_updated()``).

    Attributes:
        chat (Chat): The chat the change happened in, bound to the client.
        from_user (User): Who made the change.
        date (datetime): When the change happened.
        old_chat_member (ChatMember): The member before the change. ``None``
            when the user wasn't in the chat.
        new_chat_member (ChatMember): The member after the change. ``None``
            when the user is no longer in the chat.
        invite_link (ChatInviteLink): The invite link the user joined by, if
            any.
        via_join_request (bool): Whether the user joined after a join request
            sent without an invite link was approved. New in oxigram, past
            Pyrogram 2.0.106.
        via_chat_folder_invite_link (bool): Whether the user joined through a
            chat folder's invite link. New in oxigram, past Pyrogram 2.0.106.
    """

    def __init__(
        self,
        *,
        chat: Chat | None = None,
        from_user: User | None = None,
        date: datetime | None = None,
        old_chat_member: ChatMember | None = None,
        new_chat_member: ChatMember | None = None,
        invite_link: ChatInviteLink | None = None,
        via_join_request: bool = False,
        via_chat_folder_invite_link: bool = False,
        client: Client | None = None,
    ) -> None:
        self.chat = chat
        self.from_user = from_user
        self.date = date
        self.old_chat_member = old_chat_member
        self.new_chat_member = new_chat_member
        self.invite_link = invite_link
        self.via_join_request = via_join_request
        self.via_chat_folder_invite_link = via_chat_folder_invite_link
        self._client = client

    @classmethod
    def _parse(cls, client: Client, data: dict[str, Any]) -> ChatMemberUpdated:
        from .chat import Chat
        from .invite_link import ChatInviteLink
        from .user import User

        def member(value: dict[str, Any] | None) -> ChatMember | None:
            return ChatMember._from_dict(value, client) if value else None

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
            via_join_request=bool(data.get("via_join_request")),
            via_chat_folder_invite_link=bool(data.get("via_chat_folder_invite_link")),
            client=client,
        )

    def __repr__(self) -> str:
        return f"ChatMemberUpdated(chat={self.chat!r}, from_user={self.from_user!r})"
