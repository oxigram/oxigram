"""`Client.decline_all_chat_join_requests` — decline every request to join a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def decline_all_chat_join_requests(
    self: Client, chat_id: int | str, invite_link: str | None = None
) -> bool:
    """Decline every pending request to join a chat, or only those made
    through ``invite_link``."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().hide_all_chat_join_requests, resolved, False, invite_link
    )
    return True
