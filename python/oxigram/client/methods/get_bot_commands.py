"""`Client.get_bot_commands` — the bot's command list."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import BotCommand, BotCommandScope, BotCommandScopeDefault

if TYPE_CHECKING:
    from .. import Client


async def get_bot_commands(
    self: Client, scope: BotCommandScope | None = None, language_code: str = ""
) -> list[BotCommand]:
    """The commands the bot's menu lists for a scope and language."""
    scope = scope or BotCommandScopeDefault()
    payload = await self._call(
        self._require_client().get_bot_commands,
        json.dumps(await scope._to_dict(self)),
        language_code,
    )
    return [BotCommand(**command) for command in json.loads(payload)]
