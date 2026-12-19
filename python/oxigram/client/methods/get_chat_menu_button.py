"""`Client.get_chat_menu_button` — the bot's menu button."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import MenuButton

if TYPE_CHECKING:
    from .. import Client


async def get_chat_menu_button(self: Client, chat_id: int | str | None = None) -> MenuButton:
    """The bot's menu button in one private chat, or (no ``chat_id``) the
    default."""
    resolved = await self._resolve_chat_id(chat_id) if chat_id is not None else None
    payload = await self._call(self._require_client().get_chat_menu_button, resolved)
    return MenuButton._from_dict(json.loads(payload))
