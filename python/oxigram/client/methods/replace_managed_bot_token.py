"""`Client.replace_managed_bot_token` — replace a managed bot's token."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def replace_managed_bot_token(self: Client, user_id: int | str) -> str:
    """Revoke the current token of a bot the bot manages and make a new one;
    the old token stops working.

    Bots only, for bots they manage (see
    :class:`~oxigram.types.ManagedBotUpdated`). New in oxigram, past Pyrogram
    2.0.106.

    Args:
        user_id: The managed bot: a numeric user id or a username (with or
            without ``@``).

    Returns:
        The bot's new token.

    Example:
        ```python
        token = await app.replace_managed_bot_token(bot_id)
        ```
    """
    return await self._call(
        self._require_client().export_bot_token, await self._resolve_chat_id(user_id), True
    )
