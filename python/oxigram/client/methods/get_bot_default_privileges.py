"""`Client.get_bot_default_privileges` — the admin rights the bot asks for."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import ChatPrivileges

if TYPE_CHECKING:
    from .. import Client


async def get_bot_default_privileges(
    self: Client, for_channels: bool | None = None
) -> ChatPrivileges | None:
    """The admin rights the bot suggests for groups (or channels), or
    ``None`` when it asks for none."""
    payload = await self._call(
        self._require_client().get_bot_default_privileges, bool(for_channels)
    )
    return ChatPrivileges._from_dict(json.loads(payload)) if payload else None
