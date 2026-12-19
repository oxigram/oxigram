"""`Client.set_chat_menu_button` — set the bot's menu button."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import MenuButton, MenuButtonDefault

if TYPE_CHECKING:
    from .. import Client


async def set_chat_menu_button(
    self: Client, chat_id: int | str | None = None, menu_button: MenuButton | None = None
) -> bool:
    """Set the bot's menu button in one private chat, or (no ``chat_id``)
    the default; no ``menu_button`` restores Telegram's default."""
    button = menu_button or MenuButtonDefault()
    resolved = await self._resolve_chat_id(chat_id) if chat_id is not None else None
    await self._call(
        self._require_client().set_chat_menu_button, resolved, json.dumps(button._to_dict())
    )
    return True
