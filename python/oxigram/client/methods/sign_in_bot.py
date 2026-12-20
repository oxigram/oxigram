"""`Client.sign_in_bot` — sign in with a bot token."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def sign_in_bot(self: Client, bot_token: str) -> User:
    """Sign in as a bot with its token.

    :meth:`Client.start` does this for you when the client has a
    ``bot_token``; call it yourself only on a client opened with
    :meth:`Client.connect`. If the session is already signed in, nothing
    changes and the current account is returned.

    Args:
        bot_token: The bot's token, from @BotFather.

    Returns:
        The bot's user; the account already signed in, if there is one.

    Example:
        ```python
        if not await app.connect():
            await app.sign_in_bot("123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11")
        await app.initialize()
        ```
    """
    payload = await self._call(self._require_client().sign_in_bot, bot_token)
    if payload is None:
        return await self.get_me()
    return User._parse(self, payload) or User()
