"""`Client.get_my_description` — the bot's description."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BotDescription

if TYPE_CHECKING:
    from .. import Client


async def get_my_description(self: Client, language_code: str | None = None) -> BotDescription:
    """Get the bot's description for a language.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        language_code: A two-letter ISO 639-1 language code. Empty or left
            out, it gets the description shown to every user whose language has no
            description of its own.

    Returns:
        The bot's description.

    Example:
        ```python
        print((await app.get_my_description()).description)
        ```
    """
    info = await self._call(self._require_client().get_bot_info, language_code or "")
    return BotDescription(description=info["description"])
