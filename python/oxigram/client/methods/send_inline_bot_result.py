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
    *,
    message_thread_id: int | None = None,
) -> Any:
    """Send one of the results an inline bot returned.

    For user accounts. The result comes from :meth:`Client.get_inline_bot_results`
    and is sent "via" the bot, as when you pick it in a Telegram app.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        query_id: The ``query_id`` of the :meth:`Client.get_inline_bot_results`
            reply the result comes from.
        result_id: The ``id`` of the result to send.
        disable_notification: Deliver the message silently: recipients get a
            notification with no sound.
        reply_to_message_id: The id of a message in the same chat to reply to.
        message_thread_id: The forum topic to send to, by the id of its first
            message. ``1``, the General topic, is the same as none.

    Returns:
        Telegram's raw ``Updates`` reply, as Pyrogram returns it.

    Example:
        ```python
        results = await app.get_inline_bot_results("gif", "cats")

        await app.send_inline_bot_result(
            chat_id, results.query_id, results.results[0].id
        )
        ```
    """
    from ... import raw
    from ..base import random_id

    # in a forum topic (other than the General one, 1), a post that replies
    # to nothing replies to the topic's first message
    thread = message_thread_id if message_thread_id != 1 else None
    reply_id = reply_to_message_id or thread
    reply_to = (
        raw.types.InputReplyToMessage(reply_to_msg_id=reply_id, top_msg_id=thread)
        if reply_id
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
