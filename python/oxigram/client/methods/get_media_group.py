"""`Client.get_media_group` — the messages of an album."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ...types import Message
    from .. import Client

# An album holds at most 10 messages, so its other members are within 9
# ids of any one of them.
_ALBUM_REACH = 9


async def get_media_group(self: Client, chat_id: int | str, message_id: int) -> list[Message]:
    """The messages of the album ``message_id`` belongs to, in order.

    Raises:
        ValueError: ``message_id`` is not positive, or the message is not
            part of an album.
    """
    if message_id <= 0:
        raise ValueError("Passed message_id is negative or equal to zero.")
    ids = range(max(1, message_id - _ALBUM_REACH), message_id + _ALBUM_REACH + 1)
    fetched: Any = await self.get_messages(chat_id, list(ids), replies=0)
    messages: list[Message] = fetched
    group_id = next((m.media_group_id for m in messages if m.id == message_id), None)
    if group_id is None:
        raise ValueError("The message doesn't belong to a media group")
    return [m for m in messages if m.media_group_id == group_id]
