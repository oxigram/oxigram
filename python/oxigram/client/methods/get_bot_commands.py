"""`Client.get_bot_commands` — the bot's command list."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BotCommand, BotCommandScope, BotCommandScopeDefault

if TYPE_CHECKING:
    from .. import Client


async def get_bot_commands(
    self: Client, scope: BotCommandScope | None = None, language_code: str = ""
) -> list[BotCommand]:
    """Get the list of commands the bot's menu shows for a scope and language.

    For bots.

    Args:
        scope: Who the list is for: a :class:`~oxigram.types.BotCommandScope`
            such as :class:`~oxigram.types.BotCommandScopeAllPrivateChats` or
            :class:`~oxigram.types.BotCommandScopeChat`. Every chat
            (:class:`~oxigram.types.BotCommandScopeDefault`) if omitted.
        language_code: A two-letter ISO 639-1 language code. Empty, the default,
            gets the list for every language without one of its own.

    Returns:
        The commands of that list, empty if none is set.

    Example:
        ```python
        for command in await app.get_bot_commands():
            print(f"/{command.command}: {command.description}")
        ```
    """
    scope = scope or BotCommandScopeDefault()
    payload = await self._call(
        self._require_client().get_bot_commands,
        await scope._to_dict(self),
        language_code,
    )
    return [BotCommand(**command) for command in payload]
