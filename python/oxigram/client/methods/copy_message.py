"""`Client.copy_message` — send a copy of a message, without the forward
header."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ...enums import ParseMode

if TYPE_CHECKING:
    from ...types import Message, MessageEntity, ReplyParameters
    from .. import Client


async def copy_message(
    self: Client,
    chat_id: int | str,
    from_chat_id: int | str,
    message_id: int,
    caption: str | None = None,
    parse_mode: ParseMode | None = None,
    caption_entities: list[MessageEntity] | None = None,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
    schedule_date: datetime | None = None,
    protect_content: bool | None = None,
    reply_markup: Any = object,
    *,
    message_thread_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
) -> Message | None:
    """Copy a message of ``from_chat_id`` into ``chat_id``: the same
    content, sent anew (see :meth:`Message.copy`)."""
    fetched: Any = await self.get_messages(from_chat_id, message_id)
    message: Message = fetched
    return await message.copy(
        chat_id,
        caption=caption,
        parse_mode=parse_mode,
        caption_entities=caption_entities,
        disable_notification=disable_notification,
        reply_to_message_id=reply_to_message_id,
        message_thread_id=message_thread_id,
        reply_parameters=reply_parameters,
        schedule_date=schedule_date,
        protect_content=protect_content,
        reply_markup=reply_markup,
    )
