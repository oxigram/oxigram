"""Sending on behalf of a business account past Pyrogram 2.0.106:
``business_connection_id`` on every sender, edit, pin, chat action and
delete, and bound methods of a business message that go through its
connection."""

from __future__ import annotations

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder, envelope
from oxigram import types
from oxigram.types import Message
from test_message_effects import SENDS, run, send_options

SENT = envelope("ok", message_id=50)["message"]
BC = "business-1"


def _client(cls=oxigram.Client):
    app = cls("t_business_sends", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(
        {"send_media_group": [SENT], "delete_messages": 1, "send_chat_action": True},
        default=SENT,
    )
    object.__setattr__(app, "_client", native)
    return app, native


def _business_message(app, **overrides):
    data = envelope("hi", message_id=7, business_connection_id=BC, **overrides)["message"]
    return Message._from_dict(app, data)


@pytest.mark.parametrize(("method", "send"), SENDS, ids=[name for name, _ in SENDS])
def test_every_sender_sends_through_a_business_connection(method, send):
    app, native = _client()
    run(send(app, business_connection_id=BC))
    assert send_options(native, method) == {"business_connection_id": BC}
    run(send(app))
    assert send_options(native, method) is None


def test_cached_media_sends_through_a_business_connection():
    app, native = _client()
    file_id = "AgACAgIAAxkBAAIBY2Y"
    run(app.send_cached_media(111, file_id, business_connection_id=BC))
    assert send_options(native, "send_cached_media") == {"business_connection_id": BC}


EDITS = [
    ("edit_message_text", lambda app, **kw: app.edit_message_text(111, 7, "new", **kw)),
    ("edit_message_text", lambda app, **kw: app.edit_message_caption(111, 7, "cap", **kw)),
    (
        "edit_message_media",
        lambda app, **kw: app.edit_message_media(111, 7, types.InputMediaPhoto("p.jpg"), **kw),
    ),
    ("edit_message_reply_markup", lambda app, **kw: app.edit_message_reply_markup(111, 7, **kw)),
    ("pin_chat_message", lambda app, **kw: app.pin_chat_message(111, 7, **kw)),
    ("unpin_chat_message", lambda app, **kw: app.unpin_chat_message(111, 7, **kw)),
    ("send_chat_action", lambda app, **kw: app.send_chat_action(111, "typing", **kw)),
    ("delete_messages", lambda app, **kw: app.delete_messages(111, 7, **kw)),
]


@pytest.mark.parametrize(("method", "call"), EDITS, ids=[name for name, _ in EDITS])
def test_edits_pins_actions_and_deletes_take_the_connection(method, call):
    app, native = _client()
    run(call(app))
    assert native.last(method)["business_connection_id"] is None
    run(call(app, business_connection_id=BC))
    assert native.last(method)["business_connection_id"] == BC


def test_pyrogram_style_calls_send_what_they_did():
    app, native = _client(pyrogram.Client)
    run(app.send_message(111, "hi", reply_to_message_id=3, disable_notification=True))
    assert native.last("send_message").options == {
        "disable_notification": True,
        "reply_to": {"message_id": 3, "message_thread_id": None},
    }
    run(app.delete_messages(111, [1, 2], revoke=False))
    assert native.last("delete_messages").args == {
        "chat_id": 111,
        "message_ids": [1, 2],
        "revoke": False,
        "business_connection_id": None,
    }


def test_bound_methods_of_a_business_message_use_its_connection():
    app, native = _client()
    message = _business_message(app)
    run(message.reply_text("hey"))
    assert send_options(native, "send_message") == {"business_connection_id": BC}
    run(message.reply_photo("p.jpg", quote=True))
    assert send_options(native, "send_photo") == {
        "reply_to": {"message_id": 7, "message_thread_id": None},
        "business_connection_id": BC,
    }
    run(message.reply_media_group([types.InputMediaPhoto("p.jpg")]))
    assert send_options(native, "send_media_group") == {"business_connection_id": BC}
    run(message.edit_text("edited"))
    assert native.last("edit_message_text")["business_connection_id"] == BC
    run(message.edit_reply_markup(None))
    assert native.last("edit_message_reply_markup")["business_connection_id"] == BC
    run(message.pin())
    assert native.last("pin_chat_message")["business_connection_id"] == BC
    run(message.unpin())
    assert native.last("unpin_chat_message")["business_connection_id"] == BC
    run(message.reply_chat_action("typing"))
    assert native.last("send_chat_action")["business_connection_id"] == BC
    run(message.delete())
    assert native.last("delete_messages")["business_connection_id"] == BC


def test_an_explicit_connection_wins_over_the_messages():
    app, native = _client()
    run(_business_message(app).reply_text("hey", business_connection_id="other"))
    assert send_options(native, "send_message") == {"business_connection_id": "other"}


def test_other_messages_send_no_connection():
    app, native = _client()
    message = Message._from_dict(app, envelope("hi", message_id=7)["message"])
    run(message.reply_text("hey"))
    assert send_options(native, "send_message") is None
    run(message.delete())
    assert native.last("delete_messages")["business_connection_id"] is None


def test_the_shims_clients_can_send_through_a_connection_too():
    app, native = _client(pyrogram.Client)
    run(app.send_message(111, "hi", business_connection_id=BC))
    assert send_options(native, "send_message") == {"business_connection_id": BC}
