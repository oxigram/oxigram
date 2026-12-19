"""`Client.get_nearby_chats` — the groups near a location."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def get_nearby_chats(self: Client, latitude: float, longitude: float) -> list[Chat]:
    """The groups near a location (user accounts only); each chat's
    ``distance`` is in meters."""
    payload = await self._call(self._require_client().get_nearby_chats, latitude, longitude)
    return [self._chat(chat) for chat in json.loads(payload)]
