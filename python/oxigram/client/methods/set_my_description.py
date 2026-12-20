"""`Client.set_my_description` — change the bot's description."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_my_description(
    self: Client, description: str | None = None, language_code: str | None = None
) -> bool:
    """Change the description shown in an empty chat with the bot.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        description: The new description, 0-512 characters. Empty or left out, it
            removes the dedicated description for ``language_code``.
        language_code: A two-letter ISO 639-1 language code: the description is
            shown to the users with that language. Empty or left out, it is
            shown to every user whose language has no description of its own.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_my_description("I fetch the weather for you.")
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_bot_info,
            language_code or "",
            description=description or "",
        )
    )
