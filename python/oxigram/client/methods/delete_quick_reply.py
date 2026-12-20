"""`Client.delete_quick_reply` — delete a quick reply."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_quick_reply(self: Client, shortcut_id: int) -> bool:
    """Delete a quick reply of your business account, with its messages.

    Needs Telegram Business. User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        shortcut_id: The quick reply, as :attr:`~oxigram.types.QuickReplyShortcut.id`
            holds it (see :meth:`Client.get_quick_replies`).

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.delete_quick_reply(shortcut.id)
        ```
    """
    return bool(await self._call(self._require_client().delete_quick_reply, shortcut_id))
