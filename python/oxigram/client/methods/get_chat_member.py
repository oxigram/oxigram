"""`Client.get_chat_member` — one member of a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatMember

if TYPE_CHECKING:
    from .. import Client


async def get_chat_member(self: Client, chat_id: int | str, user_id: int | str) -> ChatMember:
    """Get information about one member of a chat.

    In basic groups the member is looked up in the group's member list, so the
    call fails if that list is hidden from you.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        user_id: The member: a numeric user id, a username (with or without
            ``@``), or ``"me"`` / ``"self"`` for yourself.

    Returns:
        The member, with their status and, for administrators, their
        privileges.

    Example:
        ```python
        member = await app.get_chat_member(chat_id, "me")
        print(member.status)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    payload = await self._call(self._require_client().get_chat_member, resolved, resolved_user)
    return ChatMember._from_dict(payload, self)
