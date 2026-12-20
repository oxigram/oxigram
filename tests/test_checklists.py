"""Checklists, past Pyrogram 2.0.106: checklist media, the tasks-done and
tasks-added service messages, replies to a task, and what the shims see."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageEntityType, MessageMediaType, MessageServiceType
from oxigram.types import Message

CHECKLIST = {
    "v": 1,
    "title": "Groceries",
    "title_entities": [{"type": "expandable_blockquote", "offset": 0, "length": 9}],
    "tasks": [
        {"id": 1, "text": "milk", "text_entities": None},
        {
            "id": 2,
            "text": "eggs",
            "completed_by_user": {"v": 1, "id": 7},
            "completion_date": 1750000000,
        },
        {
            "id": 3,
            "text": "bread",
            "completed_by_chat": {"v": 1, "id": -1009, "type": "channel", "title": "News"},
            "completion_date": 1750000001,
        },
    ],
    "others_can_add_tasks": True,
    "others_can_mark_tasks_as_done": False,
}


def message(cls=oxigram.Client, **fields):
    app = cls("t_checklists", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update(text=None, **fields)
    return app, Message._from_dict(app, data)


def test_checklist_media():
    app, msg = message(media="checklist", checklist=CHECKLIST)
    assert msg.media is MessageMediaType.CHECKLIST
    checklist = msg.checklist
    assert checklist.title == "Groceries"
    assert checklist.title_entities[0].type is MessageEntityType.EXPANDABLE_BLOCKQUOTE
    assert [task.id for task in checklist.tasks] == [1, 2, 3]
    assert checklist.tasks[0].completed_by_user is None
    assert checklist.tasks[0].completion_date is None
    assert checklist.tasks[1].completed_by_user.id == 7
    assert checklist.tasks[1].completion_date is not None
    assert checklist.tasks[2].completed_by_chat.id == -1009
    assert (checklist.others_can_add_tasks, checklist.others_can_mark_tasks_as_done) == (
        True,
        False,
    )
    assert asyncio.run(filters.checklist(app, msg))
    assert asyncio.run(filters.media(app, msg))


def test_checklist_in_an_external_reply():
    _, msg = message(external_reply={"media": "checklist", "checklist": CHECKLIST})
    assert msg.external_reply.checklist.tasks[2].text == "bread"


def test_reply_to_a_checklist_task():
    _, msg = message(reply_to_message_id=5, reply_to_checklist_task_id=2)
    assert msg.reply_to_checklist_task_id == 2


def test_checklist_services():
    app, msg = message(
        service="checklist_tasks_done",
        checklist_tasks_done={"marked_as_done_task_ids": [1, 2], "marked_as_not_done_task_ids": []},
    )
    assert msg.service is MessageServiceType.CHECKLIST_TASKS_DONE
    done = msg.checklist_tasks_done
    assert (done.marked_as_done_task_ids, done.marked_as_not_done_task_ids) == ([1, 2], None)
    assert done.checklist_message is None
    assert asyncio.run(filters.checklist_tasks_done(app, msg))

    app, msg = message(
        service="checklist_tasks_added",
        checklist_tasks_added={"tasks": [{"id": 4, "text": "jam"}]},
    )
    assert msg.service is MessageServiceType.CHECKLIST_TASKS_ADDED
    assert msg.checklist_tasks_added.tasks[0].text == "jam"
    assert asyncio.run(filters.checklist_tasks_added(app, msg))


def test_the_shims_see_no_new_kinds():
    _, msg = message(pyrogram.Client, media="checklist", checklist=CHECKLIST)
    assert msg.media is None
    _, msg = message(
        pyrogram.Client,
        service="checklist_tasks_added",
        checklist_tasks_added={"tasks": []},
    )
    assert msg.service is None
    # entity kinds Pyrogram didn't know are mapped, as in `entities`
    _, msg = message(pyrogram.Client, media="checklist", checklist=CHECKLIST)
    assert msg.checklist.title_entities[0].type is MessageEntityType.BLOCKQUOTE
