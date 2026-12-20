"""`Client.get_my_short_description` — the bot's short description."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BotShortDescription

if TYPE_CHECKING:
    from .. import Client


async def get_my_short_description(
    self: Client, language_code: str | None = None
) -> BotShortDescription:
    """Get the bot's short description for a language.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        language_code: A two-letter ISO 639-1 language code. Empty or left
            out, it gets the short description shown to every user whose language has no
            short description of its own.

    Returns:
        The bot's short description.

    Example:
        ```python
        print((await app.get_my_short_description()).short_description)
        ```
    """
    info = await self._call(self._require_client().get_bot_info, language_code or "")
    return BotShortDescription(short_description=info["about"])
