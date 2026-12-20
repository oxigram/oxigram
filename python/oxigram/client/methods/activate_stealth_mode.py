"""`Client.activate_stealth_mode` — watch stories unseen (Premium)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import StealthMode

if TYPE_CHECKING:
    from .. import Client


async def activate_stealth_mode(
    self: Client, past: bool = True, future: bool = True
) -> StealthMode:
    """Turn on stealth mode, to watch stories without being seen.

    Needs Telegram Premium. Once used, stealth mode can't be turned on again
    until the returned cooldown ends.

    Args:
        past: Erase your story views of the last 5 minutes.
        future: Hide your story views of the next 25 minutes.

    Returns:
        The stealth mode's state: when it ends and when it can be turned on
        again.

    Example:
        ```python
        mode = await app.activate_stealth_mode()
        print(mode.active_until_date, mode.cooldown_until_date)
        ```
    """
    payload = await self._call(self._require_client().activate_stealth_mode, past, future)
    return StealthMode._parse(payload if payload else {})
