"""`Client.ban_chat_member` — ban (and kick) a member of a chat."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def ban_chat_member(
    self: Client,
    chat_id: int | str,
    user_id: int | str,
    until_date: datetime | None = None,
) -> Message | bool:
    """Ban a member from a chat, removing them from it.

    In supergroups and channels the user can't return through invite links
    until they are unbanned, unless the ban expires. In basic groups the user
    is only removed; they can be added back. You need the right to ban users.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        user_id: The member to ban: a numeric user id or a username (with or
            without ``@``).
        until_date: When the ban ends. Telegram treats less than 30 seconds
            or more than 366 days from now as forever. Bans forever if omitted.

    Returns:
        The service message announcing the removal when Telegram sends one,
        otherwise ``True``.

    Example:
        ```python
        from datetime import datetime, timedelta

        # Ban for good
        await app.ban_chat_member(chat_id, user_id)

        # Ban for a day
        await app.ban_chat_member(chat_id, user_id, datetime.now() + timedelta(days=1))
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    payload = await self._call(
        self._require_client().ban_chat_member,
        resolved,
        resolved_user,
        datetime_to_timestamp(until_date),
    )
    return await Message._parse(self, payload) if payload else True
