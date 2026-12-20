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
    """Share a story in a chat, as a message.

    The sent message carries the story in its ``story`` attribute.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        from_chat_id: The user or channel that posted the story: a numeric
            chat id, a username (with or without ``@``), or ``"me"`` /
            ``"self"`` for your own.
        story_id: The id of the story to share.
        disable_notification: Deliver the message silently: recipients get a
            notification with no sound.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        schedule_date: When to send the message, instead of now. Telegram
            holds it in the chat's scheduled messages until then.
        protect_content: Keep the message from being forwarded or saved.
        reply_markup: An inline keyboard, a custom reply keyboard, or an
            instruction to remove the reply keyboard or force a reply.
        message_thread_id: The forum topic to send to, by the id of its
            first message.
        reply_parameters: What to reply to, when ``reply_to_message_id`` is not
            enough: a message in another chat, or a quote of part of it.

    Returns:
        The sent message.

    Raises:
        ValueError: When both ``reply_to_message_id`` and ``reply_parameters``
            are given.

    Example:
        ```python
        await app.forward_story("me", "username", story_id)
        ```
    """
    from_chat = await self._resolve_chat_id(from_chat_id)
    return await self._send(
        self._require_client().send_story_message,
        chat_id,
        from_chat,
        story_id,
        await self._send_options(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        await self._reply_markup(reply_markup),
    )
