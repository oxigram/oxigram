"""`Client.edit_message_checklist` — replace the checklist of a message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import InlineKeyboardMarkup, InputChecklist, Message
    from .. import Client


async def edit_message_checklist(
    self: Client,
    chat_id: int | str,
    message_id: int,
    checklist: InputChecklist,
    reply_markup: InlineKeyboardMarkup | None = None,
    *,
    business_connection_id: str | None = None,
) -> Message:
    """Replace the checklist of a checklist message with a new one.

    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the message is in: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for your own
            Saved Messages.
        message_id: The id of the checklist message.
        checklist: The new checklist.
        reply_markup: The message's new inline keyboard.
        business_connection_id: The id of the business connection to edit the message
            through, when it is a business account's message; bots only. A business
            message's :attr:`~oxigram.types.Message.business_connection_id` names it.

    Returns:
        The edited message.

    Example:
        ```python
        from oxigram.types import InputChecklist, InputChecklistTask

        await app.edit_message_checklist(
            chat_id,
            message.id,
            InputChecklist("Groceries", [InputChecklistTask(1, "Oat milk")]),
        )
        ```
    """
    return await self._send(
        self._require_client().edit_message_checklist,
        chat_id,
        message_id,
        await checklist._to_native(self),
        await self._reply_markup(reply_markup),
        business_connection_id,
    )
