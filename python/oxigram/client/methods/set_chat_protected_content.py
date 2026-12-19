"""`Client.set_chat_protected_content` — protect a chat's content from forwarding."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_protected_content(self: Client, chat_id: int | str, enabled: bool) -> bool:
    """Turn content protection (no forwarding, no saving) on or off."""
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_chat_protected_content, resolved, enabled)
    return True
