"""`Client.answer_guest_query` — reply to a message that summoned the bot."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import SentGuestMessage

if TYPE_CHECKING:
    from ...types import InlineQueryResult
    from .. import Client


async def answer_guest_query(
    self: Client, guest_query_id: str, result: InlineQueryResult
) -> SentGuestMessage:
    """Reply to a message that summoned the bot in a chat it is not a member of.

    The reply is sent in that chat as an inline message. Bots with guest mode
    on only (:attr:`~oxigram.types.User.supports_guest_queries`). New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        guest_query_id: The query to answer: the
            :attr:`~oxigram.types.Message.guest_query_id` of the message
            :attr:`~oxigram.Client.on_guest_message` received.
        result: The message to send, as any of the ``InlineQueryResult*`` types,
            such as :class:`~oxigram.types.InlineQueryResultArticle`.

    Returns:
        The sent message's details: its ``inline_message_id``.

    Example:
        ```python
        from oxigram.types import InlineQueryResultArticle, InputTextMessageContent


        @app.on_guest_message()
        async def summoned(client, message):
            await client.answer_guest_query(
                message.guest_query_id,
                InlineQueryResultArticle("Reply", InputTextMessageContent("Hello there!")),
            )
        ```
    """
    inline_message_id = await self._call(
        self._require_client().answer_guest_query,
        int(guest_query_id),
        await result._write(self),
    )
    return SentGuestMessage(inline_message_id=inline_message_id)
