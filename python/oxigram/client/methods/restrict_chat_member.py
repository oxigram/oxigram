"""`Client.restrict_chat_member` — restrict what a member can do."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Chat, ChatPermissions
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def restrict_chat_member(
    self: Client,
    chat_id: int | str,
    user_id: int | str,
    permissions: ChatPermissions | None = None,
    until_date: datetime | None = None,
) -> Chat:
    """Restrict what a member of a supergroup can do.

    The member keeps only the rights ``permissions`` grants; a right left
    unset is not granted, so an empty :class:`~oxigram.types.ChatPermissions`
    mutes them. Basic groups have no per-member permissions: the call fails
    there. You need the right to ban users.

    Args:
        chat_id: The supergroup: a numeric chat id or a username (with or
            without ``@``).
        user_id: The member to restrict: a numeric user id or a username (with
            or without ``@``).
        permissions: What the member may still do. Omitted, the member is
            muted.
        until_date: When the restriction ends. Telegram treats less than 30
            seconds or more than 366 days from now as forever. Restricts
            forever if omitted.

    Returns:
        The chat.

    Example:
        ```python
        from datetime import datetime, timedelta

        from oxigram.types import ChatPermissions

        # Mute for an hour
        await app.restrict_chat_member(
            chat_id, user_id, ChatPermissions(), datetime.now() + timedelta(hours=1)
        )

        # Allow text only
        await app.restrict_chat_member(chat_id, user_id, ChatPermissions(can_send_messages=True))
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    if permissions is None:
        permissions = ChatPermissions()
    payload = await self._call(
        self._require_client().restrict_chat_member,
        resolved,
        resolved_user,
        permissions._to_dict(),
        datetime_to_timestamp(until_date),
    )
    return self._chat(payload)
