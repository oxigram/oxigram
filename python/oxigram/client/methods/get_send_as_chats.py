"""`Client.get_send_as_chats` — the identities the account can send as."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def get_send_as_chats(self: Client, chat_id: int | str) -> list[Chat]:
    """The chats (the account and its channels) the account can send
    messages as in ``chat_id``."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_send_as_chats, resolved)
    return [self._chat(chat) for chat in json.loads(payload)]
