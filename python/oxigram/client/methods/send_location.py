"""`Client.send_location` — send a point on the map."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup
from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from ...types import ReplyParameters
    from .. import Client


async def send_location(
    self: Client,
    chat_id: int | str,
    latitude: float,
    longitude: float,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_effect_id: int | None = None,
) -> Message:
    """Send a location. Returns the sent Message."""
    return await self._send(
        self._require_client().send_location,
        chat_id,
        latitude,
        longitude,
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
