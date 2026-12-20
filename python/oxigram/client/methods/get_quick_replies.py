"""`Client.get_quick_replies` — your business's quick replies."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import QuickReplyShortcut

if TYPE_CHECKING:
    from .. import Client


async def get_quick_replies(self: Client) -> list[QuickReplyShortcut]:
    """Get the quick replies of your business account.

    A quick reply is a set of messages saved under a name and sent by typing
    ``/name``; greeting and away messages send one too. Needs Telegram
    Business. User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Returns:
        The quick replies, each with its first message.

    Example:
        ```python
        for shortcut in await app.get_quick_replies():
            print(shortcut.id, shortcut.name, shortcut.message_count)
        ```
    """
    payload = await self._call(self._require_client().get_quick_replies)
    return [await QuickReplyShortcut._parse(self, data) for data in payload]
