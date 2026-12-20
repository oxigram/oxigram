"""`Client.set_chat_protected_content` — protect a chat's content from forwarding."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_chat_protected_content(self: Client, chat_id: int | str, enabled: bool) -> bool:
    """Turn content protection in a chat on or off.

    While it is on, messages in the chat can't be forwarded or saved.

    Args:
        chat_id: The chat: a numeric chat id or a username (with or without
            ``@``).
        enabled: Turn protection on; ``False`` turns it off.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_chat_protected_content(chat_id, True)
        ```
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(self._require_client().set_chat_protected_content, resolved, enabled)
    return True
