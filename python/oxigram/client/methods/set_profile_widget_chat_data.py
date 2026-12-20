"""`Client.set_profile_widget_chat_data` — change what the bot's profile widget shows one user."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_profile_widget_chat_data(self: Client, user_id: int | str, chat_data: str) -> bool:
    """Change the data the bot's profile widget shows one user.

    The profile widget is the HTML page a bot can show instead of its
    profile (:class:`~oxigram.types.BotProfileWidget`); next to its public
    data (:meth:`Client.set_profile_widget_data`), each user may see data of
    their own. The Bot API has no such method yet. Bots only. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user: a numeric user id or a username (with or without
            ``@``).
        chat_data: The data the widget shows that user.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_profile_widget_chat_data(user_id, '{"points": 120}')
        ```
    """
    return bool(
        await self._call(
            self._require_client().edit_profile_widget_chat_data,
            await self._resolve_chat_id(user_id),
            chat_data,
        )
    )
