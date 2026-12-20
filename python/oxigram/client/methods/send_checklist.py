"""`Client.send_checklist` — send a checklist."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...types import Message
from ...types.reply_keyboard import ReplyMarkup

if TYPE_CHECKING:
    from ...types import InputChecklist, ReplyParameters
    from .. import Client


async def send_checklist(
    self: Client,
    chat_id: int | str,
    checklist: InputChecklist,
    *,
    business_connection_id: str | None = None,
    disable_notification: bool | None = None,
    protect_content: bool | None = None,
    message_effect_id: int | None = None,
    reply_to_message_id: int | None = None,
    reply_parameters: ReplyParameters | None = None,
    message_thread_id: int | None = None,
    schedule_date: datetime | None = None,
    paid_message_star_count: int | None = None,
    reply_markup: ReplyMarkup | None = None,
) -> Message:
    """Send a checklist: a titled list of tasks that can be marked as done.

    Bots send checklists only on behalf of a business account, through
    ``business_connection_id``; user accounts with Telegram Premium send them
    directly. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat to send to: a numeric chat id, a username (with or
            without ``@``), or ``"me"`` / ``"self"`` for your own Saved Messages.
        checklist: The checklist to send.
        business_connection_id: The id of the business connection to send the message
            through, on behalf of the business account it connects; bots only. A
            business message's :attr:`~oxigram.types.Message.business_connection_id`
            names it.
        disable_notification: Deliver the message silently: recipients get a
            notification with no sound.
        protect_content: Keep the message from being forwarded or saved.
        message_effect_id: The id of a message effect (an animation played
            when the message is shown), in private chats only.
        reply_to_message_id: The id of a message in the same chat to reply to.
            Can't be combined with ``reply_parameters``.
        reply_parameters: What to reply to, when ``reply_to_message_id`` is not
            enough: a message in another chat, or a quote of part of it.
        message_thread_id: The forum topic to send to, by the id of its
            first message.
        schedule_date: When to send the message, instead of now. Telegram
            holds it in the chat's scheduled messages until then.
        paid_message_star_count: The Telegram Stars to pay for sending the message, in a
            chat that charges for messages
            (:attr:`~oxigram.types.Chat.paid_message_star_count`); user accounts only.
        reply_markup: An inline keyboard to attach to the message.

    Returns:
        The sent message; its :attr:`~oxigram.types.Message.checklist` holds
        the checklist.

    Raises:
        ValueError: When both ``reply_to_message_id`` and ``reply_parameters``
            are given.

    Example:
        ```python
        from oxigram.types import InputChecklist, InputChecklistTask

        await app.send_checklist(
            chat_id,
            InputChecklist(
                "Groceries",
                [InputChecklistTask(1, "Milk"), InputChecklistTask(2, "Bread")],
                others_can_mark_tasks_as_done=True,
            ),
        )
        ```
    """
    return await self._send(
        self._require_client().send_checklist,
        chat_id,
        await checklist._to_native(self),
        await self._send_options(
            reply_to_message_id,
            message_thread_id,
            reply_parameters,
            message_effect_id=message_effect_id,
            business_connection_id=business_connection_id,
            paid_message_star_count=paid_message_star_count,
            disable_notification=disable_notification,
            schedule_date=schedule_date,
            protect_content=protect_content,
        ),
        await self._reply_markup(reply_markup),
    )
