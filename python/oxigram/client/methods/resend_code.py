"""`Client.resend_code` — ask for the login code again."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from ...types import SentCode

if TYPE_CHECKING:
    from .. import Client


async def resend_code(self: Client, phone_number: str, phone_code_hash: str) -> SentCode:
    """Send the login code again, by the next delivery method.

    Telegram delivers the new code the way the previous
    :class:`~oxigram.types.SentCode`'s ``next_type`` said (an SMS or a call,
    for example). User accounts only.

    Args:
        phone_number: The phone number the code was sent to. Spaces and ``+``
            are ignored.
        phone_code_hash: The ``phone_code_hash`` of the code sent before, from
            :meth:`Client.send_code`.

    Returns:
        The newly sent code. Use its ``phone_code_hash`` from now on.

    Example:
        ```python
        sent = await app.send_code(phone_number)
        sent = await app.resend_code(phone_number, sent.phone_code_hash)
        ```
    """
    phone_number = re.sub(r"[ +]", "", str(phone_number))
    payload = await self._call(self._require_client().resend_code, phone_number, phone_code_hash)
    return SentCode(**payload)
