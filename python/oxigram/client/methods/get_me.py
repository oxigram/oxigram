"""`Client.get_me` — the logged-in account."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ... import errors
from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def get_me(self: Client) -> User:
    me = User._parse(self, json.loads(await self._call(self._require_client().get_me)))
    if me is None:
        raise errors.OxigramError("the native core returned an empty user")
    return me
