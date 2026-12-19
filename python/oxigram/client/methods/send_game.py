"""`Client.send_game` — send a game (bot-only)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client


async def send_game(
    self: Client,
    chat_id: int | str,
    game_short_name: str,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    schedule_date: datetime | None = None,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
) -> Message:
    """Send a game. Returns the sent Message.

    ``game_short_name`` is the game's unique identifier, set up via
    BotFather. Bots only.
    """
    return await self._send(
        self._require_client().send_game,
        chat_id,
        game_short_name,
        bool(disable_notification),
        datetime_to_timestamp(schedule_date),
        bool(protect_content),
        await self._send_options_json(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
        ),
        await self._reply_markup_json(reply_markup),
    )
