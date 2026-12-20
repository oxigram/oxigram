"""`Client.get_quick_reply_messages` — the messages of one quick reply."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def get_quick_reply_messages(
    self: Client, shortcut_id: int, message_ids: list[int] | None = None
) -> list[Message]:
    """Get the messages a quick reply sends.

    Needs Telegram Business. User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        shortcut_id: The quick reply, as :attr:`~oxigram.types.QuickReplyShortcut.id`
            holds it (see :meth:`Client.get_quick_replies`).
        message_ids: Only get these of its messages. Left out, all of them.

    Returns:
        The messages, in the order they are sent.

    Example:
        ```python
        shortcut = (await app.get_quick_replies())[0]
        for message in await app.get_quick_reply_messages(shortcut.id):
            print(message.text)
        ```
    """
    payload = await self._call(
        self._require_client().get_quick_reply_messages, shortcut_id, message_ids
    )
    return [await Message._parse(self, data, replies=0) for data in payload]
