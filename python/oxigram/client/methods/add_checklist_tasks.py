"""`Client.add_checklist_tasks` — add tasks to a checklist."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import InputChecklistTask
    from .. import Client


async def add_checklist_tasks(
    self: Client, chat_id: int | str, message_id: int, tasks: list[InputChecklistTask]
) -> bool:
    """Add tasks to a checklist.

    User accounts only, on their own checklists or on those whose
    :attr:`~oxigram.types.Checklist.others_can_add_tasks` is set. New in
    oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the checklist is in: a numeric chat id, a username
            (with or without ``@``), or ``"me"`` / ``"self"`` for your own
            Saved Messages.
        message_id: The id of the checklist message.
        tasks: The tasks to add, with ids not yet used in the checklist.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import InputChecklistTask

        await app.add_checklist_tasks(chat_id, message.id, [InputChecklistTask(3, "Eggs")])
        ```
    """
    return bool(
        await self._call(
            self._require_client().append_todo_list,
            await self._resolve_chat_id(chat_id),
            message_id,
            [await task._to_native(self) for task in tasks],
        )
    )
