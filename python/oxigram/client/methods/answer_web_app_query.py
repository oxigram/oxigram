"""`Client.answer_web_app_query` — answer a web app query."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import SentWebAppMessage

if TYPE_CHECKING:
    from ...types import InlineQueryResult
    from .. import Client


async def answer_web_app_query(
    self: Client, web_app_query_id: str, result: InlineQueryResult
) -> SentWebAppMessage:
    """Answer a query from a Web App by sending a message on the user's behalf.

    For bots.

    Args:
        web_app_query_id: The query id the Web App received from Telegram when it
            was opened.
        result: The message to send, as any of the ``InlineQueryResult*`` types,
            such as :class:`~oxigram.types.InlineQueryResultArticle`.

    Returns:
        The sent message's details: its ``inline_message_id``, when Telegram
        returns one.

    Example:
        ```python
        from oxigram.types import InlineQueryResultArticle, InputTextMessageContent

        await app.answer_web_app_query(
            web_app_query_id,
            InlineQueryResultArticle("Order", InputTextMessageContent("Order placed!")),
        )
        ```
    """
    inline_message_id = await self._call(
        self._require_client().answer_web_app_query,
        web_app_query_id,
        await result._write(self),
    )
    return SentWebAppMessage(inline_message_id=inline_message_id)
