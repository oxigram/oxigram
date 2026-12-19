"""`Client.get_game_high_scores` — a game's high score table."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ...types import GameHighScore, User

if TYPE_CHECKING:
    from .. import Client


async def get_game_high_scores(
    self: Client, user_id: int | str, chat_id: int | str, message_id: int | None = None
) -> list[GameHighScore]:
    """The high scores of the game in ``message_id`` around ``user_id``'s."""
    if message_id is None:
        raise ValueError("get_game_high_scores needs the message_id of the game")
    payload = await self._call(
        self._require_client().get_game_high_scores,
        await self._resolve_chat_id(user_id),
        await self._resolve_chat_id(chat_id),
        message_id,
    )
    return [
        GameHighScore(
            user=User._parse(self, row["user"]) or User(),
            score=row["score"],
            position=row["position"],
        )
        for row in json.loads(payload)
    ]
