"""`Client.get_contacts` — the account's contacts."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def get_contacts(self: Client) -> list[User]:
    """The account's contacts."""
    payload = await self._call(self._require_client().get_contacts)
    return [user for data in json.loads(payload) if (user := User._parse(self, data))]
