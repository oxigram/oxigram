"""`Client.sign_in` — submit the login code."""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

from ... import errors
from ...types import TermsOfService, User

if TYPE_CHECKING:
    from .. import Client


async def sign_in(
    self: Client,
    phone_number: str,
    phone_code_hash: str,
    phone_code: str,
) -> User | TermsOfService | bool:
    """Submit the login code.

    Returns the signed-in :class:`User`; the :class:`TermsOfService`
    (or ``False``) when the account does not exist yet (sign up with an
    official client first); raises :class:`SessionPasswordNeeded` when
    the account has 2FA — continue with :meth:`check_password`.
    """
    phone_number = re.sub(r"[ +]", "", str(phone_number))
    payload = await self._call(
        self._require_client().sign_in_user,
        phone_number,
        phone_code_hash,
        str(phone_code),
    )
    data = json.loads(payload)
    status = data.get("status")
    if status == "signed_in":
        user = User._from_dict(data.get("user"))
        assert user is not None
        return user
    if status == "sign_up_required":
        terms = data.get("terms")
        if not terms:
            return False
        parsed = TermsOfService._from_dict(terms)
        assert parsed is not None
        return parsed
    raise errors.OxigramError(f"unexpected sign-in status {status!r}")
