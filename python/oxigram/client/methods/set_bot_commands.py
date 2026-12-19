"""`Client.set_bot_commands` — set the bot's command list."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BotCommand, BotCommandScope, BotCommandScopeDefault

if TYPE_CHECKING:
    from .. import Client


async def set_bot_commands(
    self: Client,
    commands: list[BotCommand],
    scope: BotCommandScope | None = None,
    language_code: str = "",
) -> bool:
    """Set the commands the bot's menu lists, for every chat or a narrower
    ``scope``, and for every language or one (an ISO 639-1 code)."""
    scope = scope or BotCommandScopeDefault()
    return bool(
        await self._call(
            self._require_client().set_bot_commands,
            [command._to_dict() for command in commands],
            await scope._to_dict(self),
            language_code,
        )
    )
