"""`Client.get_user_chat_boosts` — the boosts a user gave a chat."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import UserChatBoosts

if TYPE_CHECKING:
    from .. import Client


async def get_user_chat_boosts(
    self: Client, chat_id: int | str, user_id: int | str
) -> UserChatBoosts:
    """Get the boosts a user gave a chat.

    For bots that administer the chat. New in oxigram (not in Pyrogram
    2.0.106).

    Args:
        chat_id: The boosted chat: a numeric chat id or a username (with or
            without ``@``).
        user_id: The user: a numeric user id or a username (with or without
            ``@``).

    Returns:
        The user's boosts of the chat, with where each came from and when it
        expires.

    Example:
        ```python
        boosts = await app.get_user_chat_boosts(chat_id, user_id)
        for boost in boosts.boosts:
            print(boost.boost_id, boost.expiration_date)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    resolved_user = await self._resolve_chat_id(user_id)
    data = await self._call(self._require_client().get_user_chat_boosts, resolved, resolved_user)
    return UserChatBoosts._parse(self, data)
