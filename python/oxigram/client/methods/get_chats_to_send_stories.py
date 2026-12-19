"""`Client.get_chats_to_send_stories` — the channels the account may post stories in."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import Chat
    from .. import Client


async def get_chats_to_send_stories(self: Client) -> list[Chat]:
    """The channels and groups the account may post stories in."""
    payload = await self._call(self._require_client().get_chats_to_send_stories)
    return [self._chat(chat) for chat in json.loads(payload)]
