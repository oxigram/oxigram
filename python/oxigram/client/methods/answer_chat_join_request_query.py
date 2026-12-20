"""`Client.answer_chat_join_request_query` — decide a join request query."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client

_RESULTS = ("approve", "decline", "queue")


async def answer_chat_join_request_query(
    self: Client, chat_join_request_query_id: str | int, result: str
) -> bool:
    """Decide a join request query: the request of a user to join a chat
    whose join requests the bot was assigned to process.

    Bots only. Answer within 10 seconds of the
    :class:`~oxigram.types.ChatJoinRequest`, or after the Mini App shown with
    :meth:`Client.send_chat_join_request_web_app`. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        chat_join_request_query_id: The query, as
            :attr:`~oxigram.types.ChatJoinRequest.query_id` holds it.
        result: ``"approve"`` lets the user join the chat, ``"decline"``
            turns them away, and ``"queue"`` leaves the decision to the
            chat's administrators.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When ``result`` is none of ``"approve"``, ``"decline"``
            and ``"queue"``.

    Example:
        ```python
        @app.on_chat_join_request()
        async def check(client, request):
            if request.query_id:
                await client.answer_chat_join_request_query(request.query_id, "approve")
        ```
    """
    choice = result.strip().lower()
    if choice not in _RESULTS:
        raise ValueError(f"result must be one of {', '.join(_RESULTS)}, not {result!r}")
    return bool(
        await self._call(
            self._require_client().set_join_chat_results,
            int(chat_join_request_query_id),
            choice,
        )
    )
