"""`Client.approve_all_chat_join_requests` — approve every request to join a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def approve_all_chat_join_requests(
    self: Client, chat_id: int | str, invite_link: str | None = None
) -> bool:
    """Approve every pending request to join a chat, or only those made
    through ``invite_link``."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().hide_all_chat_join_requests, resolved, True, invite_link
    )
    return True
