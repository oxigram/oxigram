"""`Client.get_available_reactions` — the emoji reactions Telegram offers."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import AvailableReaction

if TYPE_CHECKING:
    from .. import Client


async def get_available_reactions(self: Client) -> list[AvailableReaction]:
    """Every emoji reaction Telegram offers, Premium-only and retired
    ones included (see ``is_premium`` and ``is_active``)."""
    payload = await self._call(self._require_client().get_available_reactions)
    return [AvailableReaction(**reaction) for reaction in json.loads(payload)]
