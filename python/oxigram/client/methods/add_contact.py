"""`Client.add_contact` — add a user to the contacts."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def add_contact(
    self: Client,
    user_id: int | str,
    first_name: str,
    last_name: str = "",
    phone_number: str = "",
    share_phone_number: bool = False,
) -> User:
    """Add a user to the account's contacts under a name (and phone
    number); with ``share_phone_number`` they see the account's number."""
    resolved = await self._resolve_chat_id(user_id)
    payload = await self._call(
        self._require_client().add_contact,
        resolved,
        first_name,
        last_name,
        phone_number,
        share_phone_number,
    )
    return User._parse(self, json.loads(payload)) or User()
