"""`Client.send_code` — request the login code for a user account."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

from ... import errors
from ...types import SentCode

if TYPE_CHECKING:
    from .. import Client


async def send_code(self: Client, phone_number: str) -> SentCode:
    """Request the login code for a user account (the classic phone
    flow, like Pyrogram 2.0.106). Returns the :class:`SentCode`."""
    phone_number = re.sub(r"[ +]", "", str(phone_number))
    payload = await self._call(self._require_client().send_code, phone_number)
    data = json.loads(payload)
    sent_code = SentCode._from_dict(data)
    if sent_code is None:
        raise errors.OxigramError("the native core returned an empty sent code")
    return sent_code
