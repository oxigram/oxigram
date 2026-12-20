"""`Client.join_chat` — join a chat by id, username or invite link."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def join_chat(self: Client, chat_id: int | str) -> Chat:
    """Join a chat.

    A public supergroup or channel can be joined by its id or username; any
    chat, basic groups included, by an invite link. User accounts only: bots
    are added to chats by others.

    Args:
        chat_id: The chat to join: a numeric chat id or a username (with or
            without ``@``) of a supergroup or channel, or an invite link
            (``https://t.me/+...`` or ``https://t.me/joinchat/...``).

    Returns:
        The joined chat.

    Raises:
        ValueError: When ``chat_id`` is the id or username of a user or a basic
            group.

    Example:
        ```python
        await app.join_chat("username")

        await app.join_chat("https://t.me/+AbCdEf123456")
        ```
    """
    match = self.INVITE_LINK_RE.match(str(chat_id))
    if match:
        payload = await self._call(self._require_client().join_chat, invite_hash=match.group(1))
    else:
        resolved = await self._resolve_chat_id(chat_id)
        payload = await self._call(self._require_client().join_chat, resolved)
    return self._chat(payload)
