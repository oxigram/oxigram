"""`Client.send_code` — request the login code for a user account."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from ... import errors
from ...types import SentCode

if TYPE_CHECKING:
    from .. import Client


async def send_code(self: Client, phone_number: str) -> SentCode:
    """Request a login code for a user account.

    The first step of signing in with a phone number: Telegram sends the code
    to the account's other sessions or by SMS (see the returned code's
    ``type``). Pass the code and the returned ``phone_code_hash`` to
    :meth:`Client.sign_in`. User accounts only; bots sign in with
    :meth:`Client.sign_in_bot`. :meth:`Client.start` runs this whole flow
    interactively, so you need it only to sign in your own way, on a client
    opened with :meth:`Client.connect`.

    Args:
        phone_number: The account's phone number in international format.
            Spaces and ``+`` are ignored.

    Returns:
        The sent code: how it was delivered, how a new one would be sent, and
        the ``phone_code_hash`` the next steps need.

    Example:
        ```python
        await app.connect()
        sent = await app.send_code("+1 555 010 0000")
        user = await app.sign_in("+1 555 010 0000", sent.phone_code_hash, input("Code: "))
        ```
    """
    phone_number = re.sub(r"[ +]", "", str(phone_number))
    data = await self._call(self._require_client().send_code, phone_number)
    sent_code = SentCode._from_dict(data)
    if sent_code is None:
        raise errors.OxigramError("the native core returned an empty sent code")
    return sent_code
