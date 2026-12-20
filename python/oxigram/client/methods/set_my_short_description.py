"""`Client.set_my_short_description` — change the bot's short description."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_my_short_description(
    self: Client, short_description: str | None = None, language_code: str | None = None
) -> bool:
    """Change the short description shown on the bot's profile page and sent with links to the bot.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        short_description: The new short description, 0-120 characters. Empty or left out, it
            removes the dedicated short description for ``language_code``.
        language_code: A two-letter ISO 639-1 language code: the short description is
            shown to the users with that language. Empty or left out, it is
            shown to every user whose language has no short description of its own.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_my_short_description("Weather on demand")
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_bot_info,
            language_code or "",
            about=short_description or "",
        )
    )
