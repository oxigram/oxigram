"""`Client.create_forum_topic` — open a new topic in a forum."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ... import errors
from ...types import ForumTopic, Message

if TYPE_CHECKING:
    from .. import Client


async def create_forum_topic(
    self: Client,
    chat_id: int | str,
    name: str,
    icon_color: int | None = None,
    icon_custom_emoji_id: int | None = None,
) -> ForumTopic:
    """Create a topic in a forum and return it.

    Parameters:
        chat_id: The forum (a supergroup with topics enabled, or a private
            chat with a bot that has topics).
        name: The topic's name, 1-128 characters.
        icon_color: The icon's color as an RGB integer; Telegram accepts
            0x6FB9F0, 0xFFD67E, 0xCB86DB, 0x8EEE98, 0xFF93B2 and 0xFB6F5F.
        icon_custom_emoji_id: A custom emoji to use as the icon instead.
    """
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().create_forum_topic,
        resolved,
        name,
        icon_color,
        icon_custom_emoji_id,
    )
    if payload is None:
        raise errors.OxigramError("Telegram's reply carried no topic")
    message = Message._from_dict(self, json.loads(payload))
    created = message.forum_topic_created
    if message.id is None or created is None:
        raise errors.OxigramError("Telegram's reply carried no topic")
    return ForumTopic(
        message_thread_id=message.id,
        name=created.name,
        icon_color=created.icon_color,
        icon_custom_emoji_id=created.icon_custom_emoji_id,
        date=message.date,
        creator=message.from_user,
        creator_chat=message.sender_chat,
        is_general=False,
        is_closed=False,
        is_pinned=False,
        is_hidden=False,
        is_my=True,
        top_message=message,
    )
