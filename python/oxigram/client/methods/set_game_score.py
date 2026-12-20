"""`Client.set_game_score` — set a user's game score."""

from __future__ import annotations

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
    """Set a user's score in a game.

    For bots. The game is the one in the message ``message_id`` of ``chat_id``,
    which the bot sent with :meth:`Client.send_game`. Both are required.

    Args:
        user_id: The user whose score to set: a numeric user id or a username
            (with or without ``@``).
        score: The new score.
        force: Set the score even when it's lower than the user's current one.
        disable_edit_message: Leave the game message as it is, instead of
            updating it with the new high scores.
        chat_id: The chat with the game message: a numeric chat id or a
            username (with or without ``@``).
        message_id: The id of the game message.

    Returns:
        The edited game message, or ``True`` when the message wasn't edited.

    Raises:
        ValueError: When ``chat_id`` or ``message_id`` is missing.

    Example:
        ```python
        await app.set_game_score(
            user_id, 1500, chat_id=message.chat.id, message_id=message.id
        )
        ```
    """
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
    return await Message._parse(self, payload) if payload else True
