"""`Client.set_bot_default_privileges` — set the admin rights the bot asks for."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import ChatPrivileges
    from .. import Client


async def set_bot_default_privileges(
    self: Client, privileges: ChatPrivileges | None = None, for_channels: bool | None = None
) -> bool:
    """Set the admin rights the bot suggests when it is added to groups, or
    with ``for_channels`` to channels; ``None`` asks for none."""
    rights = privileges._to_dict() if privileges is not None else {}
    return bool(
        await self._call(
            self._require_client().set_bot_default_privileges,
            json.dumps(rights),
            bool(for_channels),
        )
    )
