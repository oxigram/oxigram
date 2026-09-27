"""`Client.get_chat_member` — one member of a chat."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import ChatMember

if TYPE_CHECKING:
    from .. import Client


async def get_chat_member(self: Client, chat_id: int | str, user_id: int | str) -> ChatMember:
    """Get information about one member of a chat."""
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    payload = await self._call(self._require_client().get_chat_member, resolved, resolved_user)
    return ChatMember._from_dict(json.loads(payload))
