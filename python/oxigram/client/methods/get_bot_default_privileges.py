"""`Client.get_bot_default_privileges` — the admin rights the bot asks for."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import ChatPrivileges

if TYPE_CHECKING:
    from .. import Client


async def get_bot_default_privileges(
    self: Client, for_channels: bool | None = None
) -> ChatPrivileges | None:
    """Get the admin rights the bot suggests when it's added to a group or channel.

    For bots. Set them with :meth:`Client.set_bot_default_privileges`.

    Args:
        for_channels: Get the rights suggested for channels, instead of groups.

    Returns:
        The suggested rights, or ``None`` when the bot suggests none.

    Example:
        ```python
        privileges = await app.get_bot_default_privileges()
        if privileges is not None:
            print(privileges.can_delete_messages)
        ```
    """
    payload = await self._call(
        self._require_client().get_bot_default_privileges, bool(for_channels)
    )
    return ChatPrivileges._from_dict(payload) if payload else None
