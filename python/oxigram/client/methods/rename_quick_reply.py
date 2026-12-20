"""`Client.rename_quick_reply` — change the name a quick reply is sent by."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def rename_quick_reply(self: Client, shortcut_id: int, name: str) -> bool:
    """Change the name a quick reply of your business account is sent by.

    Needs Telegram Business. User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        shortcut_id: The quick reply, as :attr:`~oxigram.types.QuickReplyShortcut.id`
            holds it (see :meth:`Client.get_quick_replies`).
        name: The new name, without ``/``.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.rename_quick_reply(shortcut.id, "hours")
        ```
    """
    return bool(
        await self._call(
            self._require_client().rename_quick_reply, shortcut_id, name.removeprefix("/")
        )
    )
