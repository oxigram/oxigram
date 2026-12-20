"""`Client.get_me` — the logged-in account."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ... import errors
from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def get_me(self: Client) -> User:
    """Get the account the client is logged in as.

    Returns:
        The logged-in user or bot.

    Example:
        ```python
        me = await app.get_me()
        print(me.id, me.first_name, me.username)
        ```
    """
    me = User._parse(self, await self._call(self._require_client().get_me))
    if me is None:
        raise errors.OxigramError("the native core returned an empty user")
    return me
