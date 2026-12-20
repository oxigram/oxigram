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
    """Rename a forum topic or change its icon.

    Arguments left as ``None`` keep their current value. The General topic can
    only be renamed.

    New in oxigram: Pyrogram 2.0.106 has no forum topic methods.

    Args:
        chat_id: The forum: a numeric chat id or a username (with or without
            ``@``).
        message_thread_id: The topic, by the id of its first message. The
            General topic is ``1``.
        name: The topic's new name.
        icon_custom_emoji_id: A custom emoji to use as the topic's icon.
            ``0`` removes the icon.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.edit_forum_topic(chat_id, message_thread_id, name="Off-topic")
        ```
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
