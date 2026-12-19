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
    """Replace (or, with ``None``, remove) the inline keyboard of a message
    sent through inline mode (bots only)."""
    return await self._call(
        self._require_client().edit_inline_message,
        inline_message_id,
        reply_markup_json=await self._reply_markup_json(reply_markup),
    )
