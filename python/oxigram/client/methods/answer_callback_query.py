"""`Client.answer_callback_query` — answer an inline keyboard button press."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def answer_callback_query(
    self: Client,
    query_id: int,
    text: str | None = None,
    show_alert: bool = False,
    url: str | None = None,
    cache_time: int = 0,
) -> bool:
    """Answer an inline keyboard button press."""
    await self._call(
        self._require_client().answer_callback_query,
        int(query_id),
        text,
        bool(show_alert),
        url,
        int(cache_time),
    )
    return True
