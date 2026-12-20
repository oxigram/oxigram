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
    """Set the list of commands the bot's menu shows.

    For bots. A list can be set for every chat or a narrower ``scope``, and for
    every language or one. Users see the list of the narrowest scope and the
    language that apply to them.

    Args:
        commands: The commands, as :class:`~oxigram.types.BotCommand` objects,
            in the order the menu lists them.
        scope: Who the list is for: a :class:`~oxigram.types.BotCommandScope`
            such as :class:`~oxigram.types.BotCommandScopeAllPrivateChats` or
            :class:`~oxigram.types.BotCommandScopeChat`. Every chat
            (:class:`~oxigram.types.BotCommandScopeDefault`) if omitted.
        language_code: A two-letter ISO 639-1 language code: the list is shown
            to users with that language. Empty, the default, sets the list for
            every language without one of its own.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import BotCommand, BotCommandScopeAllPrivateChats

        await app.set_bot_commands(
            [
                BotCommand("start", "Start the bot"),
                BotCommand("help", "Show help"),
            ]
        )

        # A list for private chats only
        await app.set_bot_commands(
            [BotCommand("settings", "Change your settings")],
            scope=BotCommandScopeAllPrivateChats(),
        )
        ```
    """
    scope = scope or BotCommandScopeDefault()
    return bool(
        await self._call(
            self._require_client().set_bot_commands,
            [command._to_dict() for command in commands],
            await scope._to_dict(self),
            language_code,
        )
    )
