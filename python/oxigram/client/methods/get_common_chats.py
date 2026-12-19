"""`Client.get_common_chats` — the chats shared with a user."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import Chat
    from .. import Client


async def get_common_chats(self: Client, user_id: int | str) -> list[Chat]:
    """The groups and channels the account shares with a user.

    Raises:
        ValueError: ``user_id`` is not a user.
    """
    resolved = await self._resolve_chat_id(user_id)
    payload = await self._call(self._require_client().get_common_chats, resolved)
    return [self._chat(chat) for chat in json.loads(payload)]
