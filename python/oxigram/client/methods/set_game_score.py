"""`Client.set_game_score` — set a user's game score."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import Message

if TYPE_CHECKING:
    from .. import Client


async def set_game_score(
    self: Client,
    user_id: int | str,
    score: int,
    force: bool | None = None,
    disable_edit_message: bool | None = None,
    chat_id: int | str | None = None,
    message_id: int | None = None,
) -> Message | bool:
    """Set ``user_id``'s score in the game of ``message_id`` (in
    ``chat_id``). ``force`` lets the score go down; the game message is
    updated with the table unless ``disable_edit_message``. Returns the
    edited message, or True when it was not edited."""
    if chat_id is None or message_id is None:
        raise ValueError("set_game_score needs the chat_id and message_id of the game")
    payload = await self._call(
        self._require_client().set_game_score,
        await self._resolve_chat_id(user_id),
        score,
        await self._resolve_chat_id(chat_id),
        message_id,
        bool(force),
        not disable_edit_message,
    )
    return await Message._parse(self, json.loads(payload)) if payload else True
