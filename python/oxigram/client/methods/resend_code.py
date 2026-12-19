"""`Client.resend_code` — ask for the login code again."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

from ...types import SentCode

if TYPE_CHECKING:
    from .. import Client


async def resend_code(self: Client, phone_number: str, phone_code_hash: str) -> SentCode:
    """Send the login code again, the way the last :class:`SentCode`'s
    ``next_type`` said."""
    phone_number = re.sub(r"[ +]", "", str(phone_number))
    payload = await self._call(self._require_client().resend_code, phone_number, phone_code_hash)
    return SentCode(**json.loads(payload))
