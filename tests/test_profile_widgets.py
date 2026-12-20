"""Bots' profile widgets (layer 237; the Bot API has none yet): setting
their data, and reading the widget back with get_chat."""

from __future__ import annotations

import oxigram
from conftest import NativeRecorder
from oxigram.types import BotProfileWidget, Chat
from test_message_effects import run


def _client(replies=None):
    app = oxigram.Client("t_profile_widgets", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies or {})
    object.__setattr__(app, "_client", native)
    return app, native


def test_set_profile_widget_data():
    app, native = _client({"edit_profile_widget_data": True})
    assert run(app.set_profile_widget_data('{"a": 1}', cache_time=60)) is True
    assert native.last("edit_profile_widget_data").args == {
        "public_data": '{"a": 1}',
        "cache_time": 60,
    }
    run(app.set_profile_widget_data(""))
    assert native.last("edit_profile_widget_data").args == {"public_data": "", "cache_time": None}


def test_set_profile_widget_chat_data():
    app, native = _client({"edit_profile_widget_chat_data": True})
    assert run(app.set_profile_widget_chat_data(8, "mine")) is True
    assert native.last("edit_profile_widget_chat_data").args == {
        "user_id": 8,
        "chat_data": "mine",
    }


def test_get_chat_carries_the_profile_widget():
    widget = {
        "html": "<b>hi</b>",
        "public_data": "{}",
        "chat_data": "",
        "can_send_queries": True,
        "can_send_background_queries": False,
    }
    chat = {"v": 1, "id": 7, "type": "bot", "first_name": "Bot", "pinned_message_id": None}
    app, _ = _client({"get_chat": {**chat, "profile_widget": widget}})
    got = run(app.get_chat(7))
    assert isinstance(got, Chat)
    assert isinstance(got.profile_widget, BotProfileWidget)
    assert got.profile_widget.html == "<b>hi</b>"
    assert got.profile_widget.can_send_queries is True
    app, _ = _client({"get_chat": chat})
    assert run(app.get_chat(7)).profile_widget is None
