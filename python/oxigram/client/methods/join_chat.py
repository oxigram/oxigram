"""`Client.join_chat` — join a chat by id, username or invite link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def join_chat(self: Client, chat_id: int | str) -> Chat:
    """Join a public supergroup or channel (id or username), or any chat by
    its invite link. Returns the joined chat."""
    match = self.INVITE_LINK_RE.match(str(chat_id))
    if match:
        payload = await self._call(self._require_client().join_chat, invite_hash=match.group(1))
    else:
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(self._require_client().join_chat, resolved)
    return self._chat(payload)
