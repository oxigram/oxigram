"""`Client.activate_stealth_mode` — watch stories unseen (Premium)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import StealthMode

if TYPE_CHECKING:
    from .. import Client


async def activate_stealth_mode(
    self: Client, past: bool = True, future: bool = True
) -> StealthMode:
    """Turn on stealth mode (Premium): ``past`` erases the account's story
    views of the last 5 minutes, ``future`` hides those of the next 25."""
    payload = await self._call(self._require_client().activate_stealth_mode, past, future)
    return StealthMode._parse(json.loads(payload) if payload else {})
