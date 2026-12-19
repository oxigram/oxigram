"""`Client.get_all_stories` — the stories of every chat the account follows."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from ...types import ChatStories

if TYPE_CHECKING:
    from .. import Client


async def get_all_stories(self: Client, hidden: bool = False) -> AsyncIterator[ChatStories]:
    """Iterate over the chats the account follows that have stories up,
    each with its stories, as the story list shows them. ``hidden`` lists
    the chats whose stories the account hid instead."""
    state: str | None = None
    first = True
    while True:
        payload = await self._call(
            self._require_client().get_all_stories_page, hidden, not first, state
        )
        page = json.loads(payload)
        for data in page["chats"]:
            yield ChatStories._parse(self, data)
        state, first = page["state"], False
        if not page["has_more"] or not page["chats"]:
            return
