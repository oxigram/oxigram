"""`Client.mark_checklist_tasks_as_done` — tick or untick tasks of a checklist."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from .. import Client


async def mark_checklist_tasks_as_done(
    self: Client,
    chat_id: int | str,
    message_id: int,
    marked_as_done_task_ids: Iterable[int] | None = None,
    marked_as_not_done_task_ids: Iterable[int] | None = None,
) -> bool:
    """Mark tasks of a checklist as done or as not done.

    User accounts only, on their own checklists or on those whose
    :attr:`~oxigram.types.Checklist.others_can_mark_tasks_as_done` is set.
    New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the checklist is in: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for your own
            Saved Messages.
        message_id: The id of the checklist message.
        marked_as_done_task_ids: The ids of the tasks to mark as done.
        marked_as_not_done_task_ids: The ids of the tasks to mark as not done.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.mark_checklist_tasks_as_done(
            chat_id, message.id, marked_as_done_task_ids=[1, 2]
        )
        ```
    """
    return bool(
        await self._call(
            self._require_client().toggle_todo_completed,
            await self._resolve_chat_id(chat_id),
            message_id,
            list(marked_as_done_task_ids or []),
            list(marked_as_not_done_task_ids or []),
        )
    )
