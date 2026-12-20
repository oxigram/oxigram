"""`Client.answer_widget_query` — answer a query from a widget."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def answer_widget_query(self: Client, widget_query_id: str, data: str | None = None) -> bool:
    """Answer a query from a widget: one in a message
    (:class:`~oxigram.types.WidgetQuery`), a shared widget in a forwarded
    message (:class:`~oxigram.types.SharedWidgetQuery`) or the bot's profile
    widget (:class:`~oxigram.types.ProfileWidgetQuery`).

    The query must be answered within 15 seconds. The answer reaches only
    the widget that sent the query, and leaves the widget's data as it is:
    :meth:`Client.edit_message_widget_data` and
    :meth:`Client.edit_shared_widget_data` change that. The queries'
    ``answer`` methods are shortcuts for this one. Bots only. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        widget_query_id: The id of the query to answer, from the query's
            ``id``.
        data: The data to send back to the widget, 0-1024 bytes.

    Returns:
        ``True`` on success.

    Example:
        ```python
        @app.on_widget_query()
        async def query(client, query):
            await client.answer_widget_query(query.id, '{"score": 10}')
        ```
    """
    return bool(
        await self._call(self._require_client().answer_widget_query, int(widget_query_id), data)
    )
