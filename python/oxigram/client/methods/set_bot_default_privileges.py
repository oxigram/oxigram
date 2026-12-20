"""`Client.set_bot_default_privileges` — set the admin rights the bot asks for."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import ChatPrivileges
    from .. import Client


async def set_bot_default_privileges(
    self: Client, privileges: ChatPrivileges | None = None, for_channels: bool | None = None
) -> bool:
    """Set the admin rights the bot suggests when it's added to a group or channel.

    For bots. Telegram's apps preselect these rights when a user adds the bot
    as an administrator.

    Args:
        privileges: The rights to suggest, as
            :class:`~oxigram.types.ChatPrivileges`. ``None``, the default,
            suggests none.
        for_channels: Set the rights suggested when the bot is added to
            channels, instead of groups.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import ChatPrivileges

        await app.set_bot_default_privileges(
            ChatPrivileges(can_delete_messages=True, can_restrict_members=True)
        )

        await app.set_bot_default_privileges(
            ChatPrivileges(can_post_messages=True), for_channels=True
        )
        ```
    """
    rights = privileges._to_dict() if privileges is not None else {}
    return bool(
        await self._call(
            self._require_client().set_bot_default_privileges,
            rights,
            bool(for_channels),
        )
    )
