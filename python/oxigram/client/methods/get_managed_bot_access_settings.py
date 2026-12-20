"""`Client.get_managed_bot_access_settings` — who may use a managed bot."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import BotAccessSettings, User

if TYPE_CHECKING:
    from .. import Client


async def get_managed_bot_access_settings(self: Client, user_id: int | str) -> BotAccessSettings:
    """Get who may use a bot the bot manages.

    Bots only, for bots they manage (see
    :class:`~oxigram.types.ManagedBotUpdated`). New in oxigram, past Pyrogram
    2.0.106.

    Args:
        user_id: The managed bot: a numeric user id or a username (with or
            without ``@``).

    Returns:
        The managed bot's access settings.

    Example:
        ```python
        settings = await app.get_managed_bot_access_settings(bot_id)
        print(settings.is_access_restricted)
        ```
    """
    data = await self._call(
        self._require_client().get_bot_access_settings, await self._resolve_chat_id(user_id)
    )
    users = [
        user
        for user in (User._parse(self, raw) for raw in data.get("added_users") or [])
        if user is not None
    ]
    return BotAccessSettings(
        is_access_restricted=bool(data.get("is_access_restricted")),
        added_users=users or None,
    )
