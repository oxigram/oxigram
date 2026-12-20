"""`Client.get_dialogs_count` — the number of dialogs on the account."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def get_dialogs_count(self: Client, pinned_only: bool = False) -> int:
    """Count your dialogs.

    User accounts only: bots have no dialog list.

    Args:
        pinned_only: Count only your pinned dialogs.

    Returns:
        The number of dialogs.

    Example:
        ```python
        total = await app.get_dialogs_count()
        pinned = await app.get_dialogs_count(pinned_only=True)
        ```
    """
    return int(await self._call(self._require_client().get_dialogs_count, pinned_only))
