"""`Client.approve_all_chat_join_requests` — approve every request to join a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def approve_all_chat_join_requests(
    self: Client, chat_id: int | str, invite_link: str | None = None
) -> bool:
    """Approve every pending request to join a chat.

    Pass ``invite_link`` to approve only the requests made through that link.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        invite_link: Only approve the requests made through this link, in
            full (``"https://t.me/+..."``). Every pending request if omitted.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.approve_all_chat_join_requests(chat_id)

        # Only those who came through one link
        await app.approve_all_chat_join_requests(chat_id, "https://t.me/+AbCdEf123")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().hide_all_chat_join_requests, resolved, True, invite_link
    )
    return True
