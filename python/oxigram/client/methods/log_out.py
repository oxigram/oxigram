"""`Client.log_out` — log out and remove the session file."""

from __future__ import annotations

import contextlib
import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def log_out(self: Client) -> bool:
    """Log out of the account and delete the session.

    The session ends on Telegram's side, the client is stopped if it was
    started, and the session file is removed (an in-memory session or session
    string simply ends). The client has to sign in again to be used.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.log_out()
        ```
    """
    await self._call(self._require_client().sign_out)
    if self.is_started:
        with contextlib.suppress(ConnectionError):
            await self.stop()
    if not (self.session_string or self.in_memory):
        with contextlib.suppress(OSError):
            os.remove(str(self.workdir / f"{self.name}.session"))
    return True
