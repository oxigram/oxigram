"""`Client.get_chat_invite_link_joiners_count` — how many users joined by a link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .get_chat_invite_link_joiners import _joiners_page

if TYPE_CHECKING:
    from .. import Client


async def get_chat_invite_link_joiners_count(
    self: Client, chat_id: int | str, invite_link: str
) -> int:
    """Count the users who joined a chat through an invite link.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        invite_link: The invite link, in full (``"https://t.me/+..."``), as
            :attr:`~oxigram.types.ChatInviteLink.invite_link` holds it.

    Returns:
        How many users joined through the link.

    Example:
        ```python
        count = await app.get_chat_invite_link_joiners_count(chat_id, "https://t.me/+AbCdEf123")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    page = await _joiners_page(self, resolved, invite_link, False, None, 1)
    return page["count"]
