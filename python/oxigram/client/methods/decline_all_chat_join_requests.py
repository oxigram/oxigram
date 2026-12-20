"""`Client.decline_all_chat_join_requests` — decline every request to join a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def decline_all_chat_join_requests(
    self: Client, chat_id: int | str, invite_link: str | None = None
) -> bool:
    """Decline every pending request to join a chat.

    Pass ``invite_link`` to decline only the requests made through that link.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        invite_link: Only decline the requests made through this link, in
            full (``"https://t.me/+..."``). Every pending request if omitted.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.decline_all_chat_join_requests(chat_id)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().hide_all_chat_join_requests, resolved, False, invite_link
    )
    return True
