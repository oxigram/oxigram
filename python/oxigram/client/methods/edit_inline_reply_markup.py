"""`Client.edit_inline_reply_markup` — edit the keyboard of an inline-mode
message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import InlineKeyboardMarkup
    from .. import Client


async def edit_inline_reply_markup(
    self: Client, inline_message_id: str, reply_markup: InlineKeyboardMarkup | None = None
) -> bool:
    """Edit only the inline keyboard of a message sent through inline mode.

    Bots only.

    Args:
        inline_message_id: The id of the inline message to edit, from the
            callback query or chosen inline result it came with.
        reply_markup: The new inline keyboard. ``None`` removes the keyboard.

    Returns:
        Whether Telegram applied the edit (``True`` on success).

    Example:
        ```python
        from oxigram.types import InlineKeyboardButton, InlineKeyboardMarkup

        await app.edit_inline_reply_markup(
            query.inline_message_id,
            InlineKeyboardMarkup([[InlineKeyboardButton("Again", callback_data="again")]]),
        )
        ```
    """
    return await self._call(
        self._require_client().edit_inline_message,
        inline_message_id,
        reply_markup=await self._reply_markup(reply_markup),
    )
