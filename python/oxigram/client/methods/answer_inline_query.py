"""`Client.answer_inline_query` — answer an inline query with article results."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .. import Client


async def answer_inline_query(
    self: Client,
    query_id: int,
    results: list[Any],
    cache_time: int = 5,
    is_personal: bool = False,
    next_offset: str | None = None,
    switch_pm_text: str | None = None,
    switch_pm_parameter: str | None = None,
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
        int(query_id),
        json.dumps(payload),
        int(cache_time),
        bool(is_personal),
        next_offset,
        switch_pm_text,
        switch_pm_parameter,
    )
    return True
