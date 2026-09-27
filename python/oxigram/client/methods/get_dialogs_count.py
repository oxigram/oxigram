"""`Client.get_dialogs_count` — the number of dialogs on the account."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_dialogs_count(self: Client, pinned_only: bool = False) -> int:
    """The number of dialogs the account has (pinned ones only with
    ``pinned_only``)."""
    return int(await self._call(self._require_client().get_dialogs_count, pinned_only))
