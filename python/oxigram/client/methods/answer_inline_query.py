"""`Client.answer_inline_query` — answer an inline query."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import InlineQueryResult
    from .. import Client


async def answer_inline_query(
    self: Client,
    inline_query_id: str,
    results: list[InlineQueryResult],
    cache_time: int = 300,
    is_gallery: bool = False,
    is_personal: bool = False,
    next_offset: str = "",
    switch_pm_text: str = "",
    switch_pm_parameter: str = "",
) -> bool:
    """Answer an inline query with up to 50 results (any of the
    ``InlineQueryResult*`` types). Results are cached for ``cache_time``
    seconds, per user with ``is_personal``; ``next_offset`` is what the
    next query for more results carries, and ``switch_pm_text`` shows a
    button that opens the bot's chat with ``/start switch_pm_parameter``."""
    payload = [await result._write(self) for result in results]
    await self._call(
        self._require_client().answer_inline_query,
        int(inline_query_id),
        json.dumps(payload),
        cache_time,
        is_gallery,
        is_personal,
        next_offset or None,
        switch_pm_text or None,
        switch_pm_parameter or None,
    )
    return True
