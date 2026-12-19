"""`Client.report_stories` — report stories."""

from __future__ import annotations

import json
from collections.abc import Iterable
from typing import TYPE_CHECKING

from ...types import ReportResult

if TYPE_CHECKING:
    from .. import Client


async def report_stories(
    self: Client,
    chat_id: int | str,
    story_ids: int | Iterable[int],
    option: bytes = b"",
    message: str = "",
) -> ReportResult:
    """Report stories, one step at a time.

    The first call (no ``option``) answers with the reasons to choose from;
    call again with the chosen ``ReportOption.option``, and with a
    ``message`` when Telegram asks for a comment, until the result's
    ``type`` is ``"reported"``.
    """
    ids = [story_ids] if isinstance(story_ids, int) else list(story_ids)
    resolved = await self._resolve_chat_id(chat_id)
    payload = await self._call(
        self._require_client().report_stories, resolved, ids, option, message
    )
    return ReportResult._parse(json.loads(payload))
