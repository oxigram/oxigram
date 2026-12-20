"""`Client.save_prepared_inline_message` — store a message for a Mini App to send."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import PreparedInlineMessage
from ...utils import timestamp_to_datetime

if TYPE_CHECKING:
    from ...types import InlineQueryResult
    from .. import Client


async def save_prepared_inline_message(
    self: Client,
    user_id: int | str,
    result: InlineQueryResult,
    allow_user_chats: bool | None = None,
    allow_bot_chats: bool | None = None,
    allow_group_chats: bool | None = None,
    allow_channel_chats: bool | None = None,
) -> PreparedInlineMessage:
    """Store a message that a user of the bot's Mini App can send, by
    passing its id to ``shareMessage`` in the Mini App.

    Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user who may send the message: a numeric user id or a
            username (with or without ``@``).
        result: The message to send, as an inline query result such as
            :class:`~oxigram.types.InlineQueryResultArticle`.
        allow_user_chats: The message can be sent to private chats with
            users.
        allow_bot_chats: The message can be sent to private chats with bots.
        allow_group_chats: The message can be sent to groups and
            supergroups.
        allow_channel_chats: The message can be sent to channels.

    Returns:
        The prepared message.

    Example:
        ```python
        from oxigram.types import InlineQueryResultArticle, InputTextMessageContent

        prepared = await app.save_prepared_inline_message(
            user_id,
            InlineQueryResultArticle("Hi", InputTextMessageContent("Hello!")),
            allow_user_chats=True,
        )
        ```
    """
    chat_types = [
        kind
        for kind, allowed in (
            ("users", allow_user_chats),
            ("bots", allow_bot_chats),
            ("groups", allow_group_chats),
            ("channels", allow_channel_chats),
        )
        if allowed
    ]
    data = await self._call(
        self._require_client().save_prepared_inline_message,
        await self._resolve_chat_id(user_id),
        await result._write(self),
        chat_types,
    )
    return PreparedInlineMessage(
        id=data["id"], expiration_date=timestamp_to_datetime(data.get("expiration_date"))
    )
