"""`Client.answer_inline_query` — answer an inline query with article results."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def answer_inline_query(
    self: Client,
    inline_query_id: str,
    results: list[Any],
    cache_time: int = 300,
    is_gallery: bool = False,
    is_personal: bool = False,
    next_offset: str = "",
    switch_pm_text: str = "",
    switch_pm_parameter: str = "",
) -> bool:
    """Answer an inline query with a list of results (articles)."""
    from ...types.inline import InlineQueryResultArticle

    payload: list[dict[str, Any]] = []
    for result in results:
        if isinstance(result, InlineQueryResultArticle):
            entry, parse_mode = result._to_result_dict()
            entry["message_text"], entities_json = await self._parse_text_entities(
                entry["message_text"], parse_mode, None
            )
            entry["entities"] = json.loads(entities_json) if entities_json else None
            payload.append(entry)
        elif isinstance(result, dict):
            payload.append(result)
        else:
            raise TypeError(f"unsupported inline result {result!r}")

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
