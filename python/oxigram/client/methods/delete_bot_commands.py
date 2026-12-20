"""`Client.delete_bot_commands` — remove the bot's command list."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BotCommandScope, BotCommandScopeDefault

if TYPE_CHECKING:
    from .. import Client


async def delete_bot_commands(
    self: Client, scope: BotCommandScope | None = None, language_code: str = ""
) -> bool:
    """Remove the list of commands set for a scope and language.

    For bots. Once it's removed, users in the scope see the commands of a
    broader scope again.

    Args:
        scope: Who the list is for: a :class:`~oxigram.types.BotCommandScope`
            such as :class:`~oxigram.types.BotCommandScopeAllPrivateChats` or
            :class:`~oxigram.types.BotCommandScopeChat`. Every chat
            (:class:`~oxigram.types.BotCommandScopeDefault`) if omitted.
        language_code: A two-letter ISO 639-1 language code. Empty, the default,
            removes the list for every language without one of its own.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import BotCommandScopeAllGroupChats

        await app.delete_bot_commands()

        await app.delete_bot_commands(scope=BotCommandScopeAllGroupChats())
        ```
    """
    scope = scope or BotCommandScopeDefault()
    return bool(
        await self._call(
            self._require_client().delete_bot_commands,
            await scope._to_dict(self),
            language_code,
        )
    )
