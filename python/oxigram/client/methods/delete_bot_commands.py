"""`Client.delete_bot_commands` — remove the bot's command list."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import BotCommandScope, BotCommandScopeDefault

if TYPE_CHECKING:
    from .. import Client


async def delete_bot_commands(
    self: Client, scope: BotCommandScope | None = None, language_code: str = ""
) -> bool:
    """Remove the command list of a scope and language; the broader ones
    apply again."""
    scope = scope or BotCommandScopeDefault()
    return bool(
        await self._call(
            self._require_client().delete_bot_commands,
            json.dumps(await scope._to_dict(self)),
            language_code,
        )
    )
