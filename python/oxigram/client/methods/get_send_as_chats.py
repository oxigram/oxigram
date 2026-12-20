"""`Client.get_send_as_chats` — the identities the account can send as."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def get_send_as_chats(self: Client, chat_id: int | str) -> list[Chat]:
    """Get the identities you can send messages as in a chat.

    Pick one with :meth:`Client.set_send_as_chat`.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).

    Returns:
        The chats you can send as: your own account and the channels you can
        post as.

    Example:
        ```python
        for chat in await app.get_send_as_chats(chat_id):
            print(chat.id, chat.title or chat.first_name)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(self._require_client().get_send_as_chats, resolved)
    return [self._chat(chat) for chat in payload]
