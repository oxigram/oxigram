"""`Client.delete_message_reaction` — remove someone's reaction from a message."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_message_reaction(
    self: Client,
    chat_id: int | str,
    message_id: int,
    *,
    user_id: int | str | None = None,
    actor_chat_id: int | str | None = None,
) -> bool:
    """Remove the reaction a user or a chat put on a message in a group or
    a supergroup.

    Needs the ``can_delete_messages`` administrator right. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        chat_id: The group or supergroup the message is in: a numeric chat
            id or a username (with or without ``@``).
        message_id: The id of the message.
        user_id: The user whose reaction to remove: a numeric user id or a
            username (with or without ``@``). Give this or ``actor_chat_id``.
        actor_chat_id: The chat whose reaction to remove, for a reaction sent
            on behalf of a chat: a numeric chat id or a username (with or
            without ``@``). Give this or ``user_id``.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When neither or both of ``user_id`` and ``actor_chat_id``
            are given.

    Example:
        ```python
        await app.delete_message_reaction(chat_id, message.id, user_id=user.id)
        ```
    """
    if (user_id is None) == (actor_chat_id is None):
        raise ValueError("give either user_id or actor_chat_id")
    actor = user_id if user_id is not None else actor_chat_id
    assert actor is not None
    return bool(
        await self._call(
            self._require_client().delete_participant_reaction,
            await self._resolve_chat_id(chat_id),
            message_id,
            await self._resolve_chat_id(actor),
        )
    )
