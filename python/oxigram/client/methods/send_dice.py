"""`Client.send_dice` — send an animated dice."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def send_dice(
    self: Client,
    chat_id: int | str,
    emoji: str = "🎲",
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any | None = None,
) -> Message:
    """Send an animated dice. Returns the sent Message.

    ``emoji`` must currently be one of "🎲", "🎯", "🏀", "⚽", "🎳" or
    "🎰"; the value is Telegram's to roll and rides the sent Message.
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_dice,
        resolved,
        emoji,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
