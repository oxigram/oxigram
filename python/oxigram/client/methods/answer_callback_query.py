"""`Client.answer_callback_query` — answer an inline keyboard button press."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def answer_callback_query(
    self: Client,
    callback_query_id: str,
    text: str | None = None,
    show_alert: bool = False,
    url: str | None = None,
    cache_time: int = 0,
) -> bool:
    """Answer the press of an inline keyboard button.

    For bots. Telegram's apps show a loading indicator on the button until the
    bot answers, so answer every callback query, even with no ``text``.
    :meth:`CallbackQuery.answer <oxigram.types.CallbackQuery.answer>` is a
    shortcut for this method.

    Args:
        callback_query_id: The id of the callback query to answer, from
            :attr:`~oxigram.types.CallbackQuery.id`.
        text: A notification to show the user. Nothing is shown if omitted.
        show_alert: Show ``text`` in an alert the user has to dismiss, instead of
            a brief notification at the top of the chat.
        url: A URL for the user's app to open, such as a game's URL for a game
            button, or a ``t.me`` link that starts the bot with a parameter.
        cache_time: How many seconds the user's app may cache this answer and
            reuse it for the same button. ``0``, the default, caches nothing.

    Returns:
        ``True`` on success.

    Example:
        ```python
        @app.on_callback_query()
        async def on_button(client, callback_query):
            await client.answer_callback_query(callback_query.id, "Done!")

            # Or as an alert the user has to dismiss
            await client.answer_callback_query(
                callback_query.id, "Are you sure?", show_alert=True
            )
        ```
    """
    await self._call(
        self._require_client().answer_callback_query,
        int(callback_query_id),
        text,
        show_alert,
        url,
        cache_time,
    )
    return True
