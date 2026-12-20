"""Checklists, past Pyrogram 2.0.106: `Checklist`, `ChecklistTask`, the
`ChecklistTasksDone` and `ChecklistTasksAdded` service messages, and the
`InputChecklist` and `InputChecklistTask` to send."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from .._compat import legacy_entities
from ..utils import timestamp_to_datetime
from .chat import Chat
from .message_entity import MessageEntity
from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client
    from ..enums import ParseMode
    from .message import Message


def _chat(client: Client | None, data: dict[str, Any] | None) -> Chat | None:
    chat = Chat._from_dict(data)
    if chat is not None and client is not None:
        chat._bind(client)
    return chat


def _entities(
    client: Client | None, data: list[dict[str, Any]] | None
) -> list[MessageEntity] | None:
    return legacy_entities(client, [MessageEntity(**entity) for entity in data or []]) or None


class ChecklistTask(Object):
    """One task of a checklist.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (int): The task's id, unique within its checklist.
        text (str): The task's text.
        text_entities (list[MessageEntity]): The formatting of ``text``.
            ``None`` without any.
        completed_by_user (User): The user who marked the task as done.
            ``None`` if it isn't done, or a chat did.
        completed_by_chat (Chat): The chat that marked the task as done.
            ``None`` if it isn't done, or a user did.
        completion_date (datetime): When the task was marked as done, in local
            time. ``None`` if it isn't done.
    """

    def __init__(
        self,
        *,
        id: int,
        text: str,
        text_entities: list[MessageEntity] | None = None,
        completed_by_user: User | None = None,
        completed_by_chat: Chat | None = None,
        completion_date: datetime | None = None,
    ) -> None:
        self.id = id
        self.text = text
        self.text_entities = text_entities
        self.completed_by_user = completed_by_user
        self.completed_by_chat = completed_by_chat
        self.completion_date = completion_date

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ChecklistTask:
        return cls(
            id=data.get("id") or 0,
            text=data.get("text") or "",
            text_entities=_entities(client, data.get("text_entities")),
            completed_by_user=User._parse(client, data.get("completed_by_user")),
            completed_by_chat=_chat(client, data.get("completed_by_chat")),
            completion_date=timestamp_to_datetime(data.get("completion_date")),
        )


def _tasks(client: Client | None, data: list[dict[str, Any]] | None) -> list[ChecklistTask]:
    return [ChecklistTask._from_dict(client, task) for task in data or []]


class Checklist(Object):
    """A checklist (``Message.checklist``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        title (str): The checklist's title.
        title_entities (list[MessageEntity]): The formatting of ``title``.
            ``None`` without any.
        tasks (list[ChecklistTask]): The tasks, in order.
        others_can_add_tasks (bool): Whether users other than its creator may
            add tasks.
        others_can_mark_tasks_as_done (bool): Whether users other than its
            creator may mark tasks as done or not done.
    """

    def __init__(
        self,
        *,
        title: str,
        title_entities: list[MessageEntity] | None = None,
        tasks: list[ChecklistTask],
        others_can_add_tasks: bool | None = None,
        others_can_mark_tasks_as_done: bool | None = None,
    ) -> None:
        self.title = title
        self.title_entities = title_entities
        self.tasks = tasks
        self.others_can_add_tasks = others_can_add_tasks
        self.others_can_mark_tasks_as_done = others_can_mark_tasks_as_done

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any] | None) -> Checklist | None:
        if not data:
            return None
        return cls(
            title=data.get("title") or "",
            title_entities=_entities(client, data.get("title_entities")),
            tasks=_tasks(client, data.get("tasks")),
            others_can_add_tasks=data.get("others_can_add_tasks"),
            others_can_mark_tasks_as_done=data.get("others_can_mark_tasks_as_done"),
        )


class ChecklistTasksDone(Object):
    """The service message of tasks of a checklist marked as done or not done
    (``Message.checklist_tasks_done``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        checklist_message (Message): The checklist's message, when the service
            message is received and it still exists. ``None`` otherwise.
        marked_as_done_task_ids (list[int]): The ids of the tasks marked as
            done.
        marked_as_not_done_task_ids (list[int]): The ids of the tasks marked
            as not done.
    """

    def __init__(
        self,
        *,
        checklist_message: Message | None = None,
        marked_as_done_task_ids: list[int] | None = None,
        marked_as_not_done_task_ids: list[int] | None = None,
    ) -> None:
        self.checklist_message = checklist_message
        self.marked_as_done_task_ids = marked_as_done_task_ids
        self.marked_as_not_done_task_ids = marked_as_not_done_task_ids

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ChecklistTasksDone:
        return cls(
            marked_as_done_task_ids=data.get("marked_as_done_task_ids") or None,
            marked_as_not_done_task_ids=data.get("marked_as_not_done_task_ids") or None,
        )


class ChecklistTasksAdded(Object):
    """The service message of tasks added to a checklist
    (``Message.checklist_tasks_added``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        checklist_message (Message): The checklist's message, when the service
            message is received and it still exists. ``None`` otherwise.
        tasks (list[ChecklistTask]): The tasks added.
    """

    def __init__(
        self,
        *,
        checklist_message: Message | None = None,
        tasks: list[ChecklistTask],
    ) -> None:
        self.checklist_message = checklist_message
        self.tasks = tasks

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ChecklistTasksAdded:
        return cls(tasks=_tasks(client, data.get("tasks")))


class InputChecklistTask(Object):
    """A task of a checklist to send, or to add to one.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (int): The task's id, unique within its checklist and positive.
        text (str): The task's text, 1-100 characters.
        parse_mode (ParseMode): How to parse ``text``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it. Only bold, italic,
            underline, strikethrough, spoiler and custom emoji formatting is
            kept.
        text_entities (list[MessageEntity]): Formatting entities to send with
            ``text``, instead of parsing it. ``text`` is then sent verbatim.
    """

    def __init__(
        self,
        id: int,
        text: str,
        parse_mode: ParseMode | None = None,
        text_entities: list[MessageEntity] | None = None,
    ) -> None:
        self.id = id
        self.text = text
        self.parse_mode = parse_mode
        self.text_entities = text_entities

    async def _to_native(self, client: Client) -> dict[str, Any]:
        text, entities = await client._parse_text_entities(
            self.text, self.parse_mode, self.text_entities
        )
        return {"id": self.id, "text": text, "text_entities": entities}


class InputChecklist(Object):
    """A checklist to send with :meth:`Client.send_checklist`, or to put in
    place of one with :meth:`Client.edit_message_checklist`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        title (str): The checklist's title, 1-255 characters.
        tasks (list[InputChecklistTask]): The tasks, 1-30 of them.
        parse_mode (ParseMode): How to parse ``title``;
            :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML) unless
            :meth:`Client.set_parse_mode` changed it. Only bold, italic,
            underline, strikethrough, spoiler and custom emoji formatting is
            kept.
        title_entities (list[MessageEntity]): Formatting entities to send with
            ``title``, instead of parsing it. ``title`` is then sent verbatim.
        others_can_add_tasks (bool): Other users can add tasks to the
            checklist.
        others_can_mark_tasks_as_done (bool): Other users can mark the tasks
            as done or not done.
    """

    def __init__(
        self,
        title: str,
        tasks: list[InputChecklistTask],
        parse_mode: ParseMode | None = None,
        title_entities: list[MessageEntity] | None = None,
        others_can_add_tasks: bool | None = None,
        others_can_mark_tasks_as_done: bool | None = None,
    ) -> None:
        self.title = title
        self.tasks = tasks
        self.parse_mode = parse_mode
        self.title_entities = title_entities
        self.others_can_add_tasks = others_can_add_tasks
        self.others_can_mark_tasks_as_done = others_can_mark_tasks_as_done

    async def _to_native(self, client: Client) -> dict[str, Any]:
        title, entities = await client._parse_text_entities(
            self.title, self.parse_mode, self.title_entities
        )
        return {
            "title": title,
            "title_entities": entities,
            "tasks": [await task._to_native(client) for task in self.tasks],
            "others_can_add_tasks": bool(self.others_can_add_tasks),
            "others_can_mark_tasks_as_done": bool(self.others_can_mark_tasks_as_done),
        }
