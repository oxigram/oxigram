"""`Client.get_chats_to_send_stories` — the channels the account may post stories in."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import Chat
    from .. import Client


async def get_chats_to_send_stories(self: Client) -> list[Chat]:
    """Get the channels and groups you may post stories in.

    Your own profile is not listed: you can always post there with
    ``"me"``.

    Returns:
        The chats you may pass as ``chat_id`` to :meth:`Client.send_story`.

    Example:
        ```python
        for chat in await app.get_chats_to_send_stories():
            print(chat.id, chat.title)
        ```
    """
    payload = await self._call(self._require_client().get_chats_to_send_stories)
    return [self._chat(chat) for chat in payload]
