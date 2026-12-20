"""`Client.get_game_high_scores` — a game's high score table."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import GameHighScore, User

if TYPE_CHECKING:
    from .. import Client


async def get_game_high_scores(
    self: Client, user_id: int | str, chat_id: int | str, message_id: int | None = None
) -> list[GameHighScore]:
    """Get the high scores of a game around a user's score.

    For bots. The game is the one in the message ``message_id`` of ``chat_id``,
    which the bot sent with :meth:`Client.send_game`.

    Args:
        user_id: The user whose neighborhood in the table to get: a numeric user
            id or a username (with or without ``@``).
        chat_id: The chat with the game message: a numeric chat id or a
            username (with or without ``@``).
        message_id: The id of the game message. Required.

    Returns:
        The high scores, each with the user, their score and their position in
        the table.

    Raises:
        ValueError: When ``message_id`` is missing.

    Example:
        ```python
        scores = await app.get_game_high_scores(user_id, message.chat.id, message.id)
        for entry in scores:
            print(entry.position, entry.user.first_name, entry.score)
        ```
    """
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
        for row in payload
    ]
