"""`Client.check_password` — answer the 2FA password."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ... import errors
from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def check_password(self: Client, password: str) -> User:
    """Answer the 2FA password of a :class:`SessionPasswordNeeded`
    sign-in. Returns the signed-in :class:`User`."""
    payload = await self._call(self._require_client().check_password, str(password))
    user = User._from_dict(json.loads(payload))
    if user is None:
        raise errors.OxigramError("the native core returned an empty user")
    return user  # type: ignore[return-value]  # narrowed by the guard
