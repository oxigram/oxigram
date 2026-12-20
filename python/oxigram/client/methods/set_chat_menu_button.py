"""`Client.set_chat_menu_button` — set the bot's menu button."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import MenuButton, MenuButtonDefault

if TYPE_CHECKING:
    from .. import Client


async def set_chat_menu_button(
    self: Client, chat_id: int | str | None = None, menu_button: MenuButton | None = None
) -> bool:
    """Set the bot's menu button, in one private chat or by default.

    For bots. The menu button sits next to the message box in the bot's private
    chats.

    Args:
        chat_id: The private chat to set the button in: the user's numeric id or
            username (with or without ``@``). Sets the default button if omitted.
        menu_button: The button: a :class:`~oxigram.types.MenuButtonCommands`
            that opens the bot's command list, a
            :class:`~oxigram.types.MenuButtonWebApp` that opens a Web App, or a
            :class:`~oxigram.types.MenuButtonDefault`. Telegram's default button
            if omitted.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import MenuButtonWebApp, WebAppInfo

        await app.set_chat_menu_button(
            menu_button=MenuButtonWebApp("Open app", WebAppInfo("https://example.com"))
        )

        # Back to the default, for one user
        await app.set_chat_menu_button(user_id)
        ```
    """
    button = menu_button or MenuButtonDefault()
    resolved = await self._resolve_chat_id(chat_id) if chat_id is not None else None
    await self._call(self._require_client().set_chat_menu_button, resolved, button._to_dict())
    return True
