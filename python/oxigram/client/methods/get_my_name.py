"""`Client.get_my_name` — the bot's name."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BotName

if TYPE_CHECKING:
    from .. import Client


async def get_my_name(self: Client, language_code: str | None = None) -> BotName:
    """Get the bot's name for a language.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        language_code: A two-letter ISO 639-1 language code. Empty or left
            out, it gets the name shown to every user whose language has no
            name of its own.

    Returns:
        The bot's name.

    Example:
        ```python
        print((await app.get_my_name()).name)
        ```
    """
    info = await self._call(self._require_client().get_bot_info, language_code or "")
    return BotName(name=info["name"])
