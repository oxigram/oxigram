"""`Client.sign_in_bot` — sign in with a bot token."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import User

if TYPE_CHECKING:
    from .. import Client


async def sign_in_bot(self: Client, bot_token: str) -> User:
    """Sign in as the bot ``bot_token`` (from @BotFather) belongs to;
    returns the bot user (the current one when already signed in)."""
    payload = await self._call(self._require_client().sign_in_bot, bot_token)
    if payload is None:
        return await self.get_me()
    return User._parse(self, json.loads(payload)) or User()
