"""`Client.edit_forum_topic` — rename a forum topic or change its icon."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def edit_forum_topic(
    self: Client,
    chat_id: int | str,
    message_thread_id: int,
    name: str | None = None,
    icon_custom_emoji_id: int | None = None,
) -> bool:
    """Rename a forum topic or change its icon; what is left None stays.

    The General topic (``message_thread_id`` 1) can only be renamed. An
    ``icon_custom_emoji_id`` of 0 removes the icon.
    """
    resolved = await self._resolve_chat_id(chat_id)
    await self._call(
        self._require_client().edit_forum_topic,
        resolved,
        message_thread_id,
        name=name,
        icon_custom_emoji_id=icon_custom_emoji_id,
    )
    return True
