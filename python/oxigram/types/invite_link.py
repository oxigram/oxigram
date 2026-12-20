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
    """An invite link of a chat.

    Returned by the invite link methods, such as
    :meth:`Client.create_chat_invite_link` and
    :meth:`Client.get_chat_invite_link`, and carried by join updates.

    Attributes:
        invite_link (str): The link itself.
        date (datetime): When the link was created.
        is_primary (bool): Whether this is the chat's primary (permanent)
            link.
        is_revoked (bool): Whether the link was revoked and no longer works.
        creator (User): The administrator who created the link. ``None`` when
            Telegram didn't say.
        name (str): The link's name, if it has one.
        creates_join_request (bool): Whether users who open the link must be
            approved by an administrator before they join.
        start_date (datetime): The link's start date, as Telegram reports it.
        expire_date (datetime): When the link expires, if it does.
        member_limit (int): How many users may join through the link, if
            limited.
        member_count (int): How many users joined through the link.
        pending_join_request_count (int): How many join requests made through
            the link are waiting for approval.
        subscription_period (int): For a subscription link, how long a
            subscription lasts, in seconds. New past Pyrogram 2.0.106.
        subscription_price (int): For a subscription link, the Telegram Stars a
            member pays each period. New past Pyrogram 2.0.106.
    """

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
        subscription_period: int | None = None,
        subscription_price: int | None = None,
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
        self.subscription_period = subscription_period
        self.subscription_price = subscription_price

    def __repr__(self) -> str:
        return f"ChatInviteLink(invite_link={self.invite_link!r})"


class ChatJoiner(Object):
    """A user who joined a chat through an invite link, or asked to.

    Returned by :meth:`Client.get_chat_invite_link_joiners` and
    :meth:`Client.get_chat_join_requests`.

    Attributes:
        user (User): The user.
        date (datetime): When they joined, or asked to.
        bio (str): The user's bio, as their join request shows it.
        pending (bool): Whether this is a join request still waiting for
            approval.
        approved_by (User): The administrator who approved the user's
            request, if one did.
    """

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
    """An administrator and how many invite links they made in a chat.

    Returned by :meth:`Client.get_chat_admins_with_invite_links`.

    Attributes:
        admin (User): The administrator.
        chat_invite_links_count (int): How many of their links still work.
        revoked_chat_invite_links_count (int): How many of their links were
            revoked.
    """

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
    """A user who joined by an invite link, and when.

    oxigram's own methods return :class:`ChatJoiner` instead; this type is
    here so code that names it still imports.

    Attributes:
        date (datetime): When the user joined.
        user (User): The user.
    """

    def __init__(self, *, date: int | datetime | None = None, user: User | None = None) -> None:
        self.date = _date(date)
        self.user = user

    def __repr__(self) -> str:
        return f"InviteLinkImporter(user={self.user!r})"


class ChatJoinRequest(Object):
    """A user's request to join a chat the bot administers.

    Handled by :class:`~oxigram.handlers.ChatJoinRequestHandler`
    (``@app.on_chat_join_request()``). Approve or decline it with the bound
    methods, which raise ``ConnectionError`` when the request isn't bound to
    a client.

    Attributes:
        chat (Chat): The chat the user asked to join, bound to the client.
        from_user (User): The user who asked.
        date (datetime): When they asked.
        bio (str): The user's bio, as the request shows it. ``None`` when
            it is empty.
        invite_link (ChatInviteLink): The invite link the request came
            through, if any.
        query_id (str): The id of the join request query, for a bot assigned
            to process the chat's join requests: answer it within 10 seconds
            with :meth:`Client.answer_chat_join_request_query`, or show a
            Mini App first with :meth:`Client.send_chat_join_request_web_app`.
            ``None`` otherwise. New in oxigram, past Pyrogram 2.0.106.
    """

    def __init__(
        self,
        *,
        chat: Chat,
        from_user: User,
        date: datetime | None = None,
        bio: str | None = None,
        invite_link: ChatInviteLink | None = None,
        client: Client | None = None,
        query_id: str | None = None,
    ) -> None:
        self.chat = chat
        self.from_user = from_user
        self.date = date
        self.bio = bio
        self.invite_link = invite_link
        self.query_id = query_id
        self._client = client

    def _ids(self) -> tuple[Client, int, int]:
        if self._client is None or self.chat.id is None or self.from_user.id is None:
            raise ConnectionError("this ChatJoinRequest is not bound to a client")
        return self._client, self.chat.id, self.from_user.id

    async def approve(self) -> bool:
        """Approve the request, letting the user in.

        A shortcut for :meth:`Client.approve_chat_join_request` with
        ``chat_id`` and ``user_id`` filled in.

        Returns:
            ``True`` on success.

        Example:
            ```python
            @app.on_chat_join_request()
            async def approve(client, request):
                await request.approve()
            ```
        """
        client, chat_id, user_id = self._ids()
        return await client.approve_chat_join_request(chat_id, user_id)

    async def decline(self) -> bool:
        """Decline the request, turning the user away.

        A shortcut for :meth:`Client.decline_chat_join_request` with
        ``chat_id`` and ``user_id`` filled in.

        Returns:
            ``True`` on success.
        """
        client, chat_id, user_id = self._ids()
        return await client.decline_chat_join_request(chat_id, user_id)

    def __repr__(self) -> str:
        return f"ChatJoinRequest(chat={self.chat!r}, from_user={self.from_user!r})"
