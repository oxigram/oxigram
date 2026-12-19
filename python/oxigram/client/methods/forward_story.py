"""`Client.forward_story` — share a story in a chat."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import Message, ReplyParameters
    from ...types.reply_keyboard import ReplyMarkup
    from .. import Client


async def forward_story(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    story_id: int,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: ReplyMarkup | None = None,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
) -> Message:
    """Share a story of ``from_chat_id`` in ``chat_id``, as a message whose
    ``story`` it is. Returns the sent Message."""
    from_chat = await self._resolve_chat_id(from_chat_id)
    return await self._send(
        self._require_client().send_story_message,
        chat_id,
        from_chat,
        story_id,
        await self._send_options_json(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        await self._reply_markup_json(reply_markup),
    )
