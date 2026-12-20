"""`Client.get_chat_menu_button` — the bot's menu button."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import MenuButton

if TYPE_CHECKING:
    from .. import Client


async def get_chat_menu_button(self: Client, chat_id: int | str | None = None) -> MenuButton:
    """Get the bot's menu button, in one private chat or by default.

    For bots.

    Args:
        chat_id: The private chat to look in: the user's numeric id or username
            (with or without ``@``). Gets the default button if omitted.

    Returns:
        The menu button: a :class:`~oxigram.types.MenuButtonCommands`, a
        :class:`~oxigram.types.MenuButtonWebApp` or a
        :class:`~oxigram.types.MenuButtonDefault`.

    Example:
        ```python
        button = await app.get_chat_menu_button()
        print(button.type)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id) if chat_id is not None else None
    payload = await self._call(self._require_client().get_chat_menu_button, resolved)
    return MenuButton._from_dict(payload)
