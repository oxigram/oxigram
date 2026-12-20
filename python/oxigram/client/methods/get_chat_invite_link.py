"""`Client.get_chat_invite_link` — details of one invite link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatInviteLink

if TYPE_CHECKING:
    from .. import Client


async def get_chat_invite_link(
    self: Client, chat_id: int | str, invite_link: str
) -> ChatInviteLink:
    """Get the details of one invite link of a chat.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        invite_link: The invite link, in full (``"https://t.me/+..."``), as
            :attr:`~oxigram.types.ChatInviteLink.invite_link` holds it.

    Returns:
        The invite link, with its creator, limits and how many users joined
        through it.

    Example:
        ```python
        link = await app.get_chat_invite_link(chat_id, "https://t.me/+AbCdEf123")
        print(link.name, link.member_count)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_chat_invite_link, resolved, invite_link)
    return ChatInviteLink(**payload)
