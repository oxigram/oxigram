"""`Client.set_managed_bot_access_settings` — change who may use a managed bot."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_managed_bot_access_settings(
    self: Client,
    user_id: int | str,
    is_access_restricted: bool,
    added_user_ids: list[int | str] | None = None,
) -> bool:
    """Change who may use a bot the bot manages.

    Bots only, for bots they manage (see
    :class:`~oxigram.types.ManagedBotUpdated`). New in oxigram, past Pyrogram
    2.0.106.

    Args:
        user_id: The managed bot: a numeric user id or a username (with or
            without ``@``).
        is_access_restricted: Let only the bot's owner and ``added_user_ids``
            use the bot. ``False`` lets everyone use it.
        added_user_ids: Up to 10 other users who may use the bot while access
            is restricted: numeric user ids or usernames (with or without
            ``@``). Ignored when ``is_access_restricted`` is ``False``.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_managed_bot_access_settings(bot_id, True, [friend_id])
        ```
    """
    added = (
        [await self._resolve_chat_id(user) for user in added_user_ids]
        if is_access_restricted and added_user_ids
        else None
    )
    return bool(
        await self._call(
            self._require_client().edit_bot_access_settings,
            await self._resolve_chat_id(user_id),
            is_access_restricted,
            added,
        )
    )
