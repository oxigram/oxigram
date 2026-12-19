"""`Client.send_inline_bot_result` — send an inline bot's result."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def send_inline_bot_result(
    self: Client,
    chat_id: int | str,
    query_id: int,
    result_id: str,
    disable_notification: bool | None = None,
    reply_to_message_id: int | None = None,
) -> Any:
    """Send one of the results :meth:`get_inline_bot_results` returned
    (user accounts only). Returns the raw ``Updates``, as Pyrogram does."""
    from ... import raw
    from ..base import random_id

    reply_to = (
        raw.types.InputReplyToMessage(reply_to_msg_id=reply_to_message_id)
        if reply_to_message_id
        else None
    )
    return await self.invoke(
        raw.functions.messages.SendInlineBotResult(
            peer=await self.resolve_peer(chat_id),
            query_id=query_id,
            id=result_id,
            random_id=random_id(),
            silent=disable_notification or None,
            reply_to=reply_to,
        )
    )
