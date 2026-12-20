"""`Client.save_prepared_keyboard_button` — store a button for a Mini App."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import PreparedKeyboardButton

if TYPE_CHECKING:
    from ...types import KeyboardButton
    from .. import Client


async def save_prepared_keyboard_button(
    self: Client, user_id: int | str, button: KeyboardButton
) -> PreparedKeyboardButton:
    """Store a keyboard button that a user of the bot's Mini App can press,
    by passing its id to ``requestChat`` in the Mini App.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user who may use the button: a numeric user id or a
            username (with or without ``@``).
        button: The button: one with ``request_users``, ``request_chat`` or
            ``request_managed_bot``.

    Returns:
        The prepared button.

    Example:
        ```python
        from oxigram.types import KeyboardButton, KeyboardButtonRequestUsers

        prepared = await app.save_prepared_keyboard_button(
            user_id,
            KeyboardButton("Pick", request_users=KeyboardButtonRequestUsers(1)),
        )
        ```
    """
    button_id = await self._call(
        self._require_client().request_web_view_button,
        await self._resolve_chat_id(user_id),
        button._to_native(),
    )
    return PreparedKeyboardButton(id=button_id)
