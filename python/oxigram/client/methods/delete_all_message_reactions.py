"""`Client.delete_all_message_reactions` — remove a user's or chat's recent reactions."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def delete_all_message_reactions(
    self: Client,
    chat_id: int | str,
    *,
    user_id: int | str | None = None,
    actor_chat_id: int | str | None = None,
) -> bool:
    """Remove up to 10000 recent reactions a user or a chat put on the
    messages of a group or a supergroup.

    Needs the ``can_delete_messages`` administrator right. New in oxigram,
    past Pyrogram 2.0.106.

    Args:
        chat_id: The group or supergroup: a numeric chat id or a username
            (with or without ``@``).
        user_id: The user whose reactions to remove: a numeric user id or a
            username (with or without ``@``). Give this or ``actor_chat_id``.
        actor_chat_id: The chat whose reactions to remove, for reactions
            sent on behalf of a chat: a numeric chat id or a username (with
            or without ``@``). Give this or ``user_id``.

    Returns:
        ``True`` on success.

    Raises:
        ValueError: When neither or both of ``user_id`` and ``actor_chat_id``
            are given.

    Example:
        ```python
        await app.delete_all_message_reactions(chat_id, user_id=spammer.id)
        ```
    """
    if (user_id is None) == (actor_chat_id is None):
        raise ValueError("give either user_id or actor_chat_id")
    actor = user_id if user_id is not None else actor_chat_id
    assert actor is not None
    return bool(
        await self._call(
            self._require_client().delete_participant_reactions,
            await self._resolve_chat_id(chat_id),
            await self._resolve_chat_id(actor),
        )
    )
