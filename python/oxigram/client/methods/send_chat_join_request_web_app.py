"""`Client.send_chat_join_request_web_app` — show a Mini App to a joining user."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def send_chat_join_request_web_app(
    self: Client, chat_join_request_query_id: str | int, web_app_url: str
) -> bool:
    """Answer a join request query by showing the user a Mini App before
    deciding: decide afterwards with
    :meth:`Client.answer_chat_join_request_query`.

    Bots only, within 10 seconds of the
    :class:`~oxigram.types.ChatJoinRequest`. New in oxigram, past Pyrogram
    2.0.106.

    Args:
        chat_join_request_query_id: The query, as
            :attr:`~oxigram.types.ChatJoinRequest.query_id` holds it.
        web_app_url: The HTTPS URL of the Mini App to open.

    Returns:
        ``True`` on success.

    Example:
        ```python
        @app.on_chat_join_request()
        async def check(client, request):
            if request.query_id:
                await client.send_chat_join_request_web_app(
                    request.query_id, "https://example.com/captcha"
                )
        ```
    """
    return bool(
        await self._call(
            self._require_client().set_join_chat_results,
            int(chat_join_request_query_id),
            None,
            web_app_url,
        )
    )
