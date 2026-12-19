"""`Client.send_game` — send a game (bot-only)."""

from __future__ import annotations

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...types import Message
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def send_game(
    self: Client,
    chat_id: int | str,
    game_short_name: str,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any | None = None,
) -> Message:
    """Send a game. Returns the sent Message.

    ``game_short_name`` is the game's unique identifier, set up via
    BotFather. Bots only, like Pyrogram's.
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().send_game,
        resolved,
        str(game_short_name),
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        reply_to_message_id,
        await self._reply_markup_json(reply_markup),
    )
    return await Message._parse(self, json.loads(payload))
