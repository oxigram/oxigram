"""`Client.request_callback_answer` — press an inline button as a user."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def request_callback_answer(
    self: Client,
    chat_id: int | str,
    message_id: int,
    callback_data: str | bytes,
    timeout: int = 10,
) -> Any:
    """Press a callback button of a bot's message (user accounts only) and
    return the bot's raw ``messages.BotCallbackAnswer``, as Pyrogram does.

    Raises:
        TimeoutError: the bot did not answer within ``timeout`` seconds.
    """
    from ... import raw

    data = callback_data.encode() if isinstance(callback_data, str) else callback_data
    request = raw.functions.messages.GetBotCallbackAnswer(
        peer=await self.resolve_peer(chat_id), msg_id=message_id, data=data
    )
    try:
        return await asyncio.wait_for(self.invoke(request), timeout)
    except asyncio.TimeoutError:
        raise TimeoutError("The bot didn't answer in time") from None
