"""`Client.answer_web_app_query` — answer a web app query."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import SentWebAppMessage

if TYPE_CHECKING:
    from ...types import InlineQueryResult
    from .. import Client


async def answer_web_app_query(
    self: Client, web_app_query_id: str, result: InlineQueryResult
) -> SentWebAppMessage:
    """Answer a query from a Web App by sending ``result`` (any inline
    result) on the user's behalf."""
    inline_message_id = await self._call(
        self._require_client().answer_web_app_query,
        web_app_query_id,
        json.dumps(await result._write(self)),
    )
    return SentWebAppMessage(inline_message_id=inline_message_id)
