"""Sending and editing checklists, marking their tasks and adding tasks,
past Pyrogram 2.0.106."""

from __future__ import annotations

import oxigram
from conftest import NativeRecorder, envelope
from oxigram.enums import MessageEntityType, ParseMode
from oxigram.types import InputChecklist, InputChecklistTask, Message, MessageEntity
from test_message_effects import run

SENT = envelope("ok", message_id=50)["message"]


def _client():
    app = oxigram.Client("t_checklist_methods", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"toggle_todo_completed": True, "append_todo_list": True}, default=SENT)
    object.__setattr__(app, "_client", native)
    return app, native


def _checklist():
    return InputChecklist(
        "**Trip**",
        [
            InputChecklistTask(1, "Pack"),
            InputChecklistTask(
                2,
                "Go",
                text_entities=[MessageEntity(type=MessageEntityType.ITALIC, offset=0, length=2)],
            ),
            InputChecklistTask(3, "<b>Rest</b>", parse_mode=ParseMode.HTML),
        ],
        others_can_add_tasks=True,
    )


def test_send_checklist_directly():
    app, native = _client()
    message = run(app.send_checklist(111, _checklist()))
    assert isinstance(message, Message)
    call = native.last("send_checklist").args
    assert call["chat_id"] == 111
    assert call["send_options"] is None and call["reply_markup"] is None
    checklist = call["checklist"]
    assert checklist["title"] == "Trip"
    assert checklist["title_entities"][0]["type"] == "bold"
    assert (checklist["others_can_add_tasks"], checklist["others_can_mark_tasks_as_done"]) == (
        True,
        False,
    )
    tasks = checklist["tasks"]
    assert tasks[0] == {"id": 1, "text": "Pack", "text_entities": None}
    assert tasks[1]["text_entities"][0]["type"] == "italic"
    assert tasks[2]["text"] == "Rest" and tasks[2]["text_entities"][0]["type"] == "bold"


def test_send_checklist_through_a_business_connection():
    app, native = _client()
    run(app.send_checklist(111, _checklist(), business_connection_id="bc", protect_content=True))
    options = native.last("send_checklist").args["send_options"]
    assert options["business_connection_id"] == "bc"
    assert options["protect_content"] is True


def test_edit_message_checklist():
    app, native = _client()
    message = run(app.edit_message_checklist(111, 50, _checklist(), business_connection_id="bc"))
    assert isinstance(message, Message)
    call = native.last("edit_message_checklist").args
    assert (call["chat_id"], call["message_id"], call["business_connection_id"]) == (111, 50, "bc")
    assert call["checklist"]["title"] == "Trip"


def test_mark_checklist_tasks_as_done():
    app, native = _client()
    assert run(app.mark_checklist_tasks_as_done(111, 50, [1, 2], (3,))) is True
    assert native.last("toggle_todo_completed").args == {
        "chat_id": 111,
        "message_id": 50,
        "completed": [1, 2],
        "incompleted": [3],
    }
    run(app.mark_checklist_tasks_as_done(111, 50, marked_as_not_done_task_ids=[1]))
    assert native.last("toggle_todo_completed").args["completed"] == []


def test_add_checklist_tasks():
    app, native = _client()
    assert run(app.add_checklist_tasks(111, 50, [InputChecklistTask(4, "__Eat__")])) is True
    call = native.last("append_todo_list").args
    assert (call["chat_id"], call["message_id"]) == (111, 50)
    assert call["tasks"][0]["text"] == "Eat"
    assert call["tasks"][0]["text_entities"][0]["type"] == "italic"
