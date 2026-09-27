"""`Client.send_location` — send a point on the map."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def send_location(
    self: Client,
    chat_id: int | str,
    latitude: float,
    longitude: float,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: Any | None = None,
    protect_content: bool | None = None,
    reply_markup: Any | None = None,
) -> Message:
    """Send a location. Returns the sent Message."""
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_location,
        resolved,
        float(latitude),
        float(longitude),
        bool(disable_notification),
        reply_to_message_id,
        self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
