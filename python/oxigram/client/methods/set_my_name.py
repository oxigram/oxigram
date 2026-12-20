"""`Client.set_my_name` — change the bot's name."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_my_name(
    self: Client, name: str | None = None, language_code: str | None = None
) -> bool:
    """Change the name shown for the bot.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        name: The new name, 0-64 characters. Empty or left out, it
            removes the dedicated name for ``language_code``.
        language_code: A two-letter ISO 639-1 language code: the name is
            shown to the users with that language. Empty or left out, it is
            shown to every user whose language has no name of its own.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_my_name("Helper Bot")
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_bot_info,
            language_code or "",
            name=name or "",
        )
    )
