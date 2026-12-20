"""`Client.create_chat_invite_link` — create an additional invite link."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...types import ChatInviteLink
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def create_chat_invite_link(
    self: Client,
    chat_id: int | str,
    name: str | None = None,
    expire_date: datetime | None = None,
    member_limit: int | None = None,
    creates_join_request: bool | None = None,
) -> ChatInviteLink:
    """Create an additional invite link for a chat.

    The chat's primary link stays as it is. The new link can be named, expire,
    be limited to a number of joins, or turn joins into requests the
    administrators approve. You need to be an administrator allowed to invite
    users.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        name: A name for the link, shown to the chat's administrators.
        expire_date: When the link stops working. It never expires if omitted.
        member_limit: How many users can join through the link at most. No
            limit if omitted.
        creates_join_request: Make users who open the link send a request to
            join, which an administrator approves or declines, instead of joining
            directly.

    Returns:
        The new invite link.

    Example:
        ```python
        from datetime import datetime, timedelta

        link = await app.create_chat_invite_link(
            chat_id,
            name="Newsletter",
            expire_date=datetime.now() + timedelta(days=7),
            member_limit=100,
        )
        print(link.invite_link)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().create_chat_invite_link,
        resolved,
        name,
        datetime_to_timestamp(expire_date),
        member_limit,
        bool(creates_join_request),
    )
    return ChatInviteLink(**payload)
