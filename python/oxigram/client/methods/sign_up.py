"""`Client.sign_up` — register a new account."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def sign_up(
    self: Client,
    phone_number: str,
    phone_code_hash: str,
    first_name: str,
    last_name: str = "",
) -> User:
    """Register a new account for a phone number whose code
    :meth:`sign_in` reported unregistered. Returns the new user."""
    phone_number = re.sub(r"[ +]", "", str(phone_number))
    payload = await self._call(
        self._require_client().sign_up, phone_number, phone_code_hash, first_name, last_name
    )
    return User._parse(self, json.loads(payload)) or User()
