"""`Client.set_send_as_chat` — choose the default identity to send as."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_send_as_chat(self: Client, chat_id: int | str, send_as_chat_id: int | str) -> bool:
    """Choose who your messages in a chat are sent as by default.

    You can send as your own account or as one of the channels
    :meth:`Client.get_send_as_chats` lists for the chat.

    Args:
        chat_id: The group, supergroup or channel: a numeric chat id or a
            username (with or without ``@``).
        send_as_chat_id: The identity to send as: your own account
            (``"me"`` / ``"self"``) or a channel, by numeric chat id or username
            (with or without ``@``).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_send_as_chat(chat_id, -1001234567890)

        # Back to your own account
        await app.set_send_as_chat(chat_id, "me")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    send_as = await self._resolve_chat_id(send_as_chat_id)
    return bool(await self._call(self._require_client().set_send_as_chat, resolved, send_as))
