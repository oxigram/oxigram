"""Managing bots and preparing Mini App messages and buttons, past
Pyrogram 2.0.106."""

from __future__ import annotations

from datetime import datetime

import oxigram
from conftest import NativeRecorder
from oxigram.types import (
    BotAccessSettings,
    InlineQueryResultArticle,
    InputTextMessageContent,
    KeyboardButton,
    KeyboardButtonRequestUsers,
    PreparedInlineMessage,
    PreparedKeyboardButton,
)
from test_message_effects import run


def _client(replies):
    app = oxigram.Client("t_managed_bots", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def test_get_and_replace_managed_bot_token():
    app, native = _client({"export_bot_token": "1:abc"})
    assert run(app.get_managed_bot_token(77)) == "1:abc"
    assert native.last("export_bot_token").args == {"user_id": 77, "revoke": False}
    run(app.replace_managed_bot_token(77))
    assert native.last("export_bot_token").args == {"user_id": 77, "revoke": True}


def test_managed_bot_access_settings():
    app, native = _client(
        {
            "get_bot_access_settings": {
                "is_access_restricted": True,
                "added_users": [{"v": 1, "id": 42, "first_name": "Ann"}],
            },
            "edit_bot_access_settings": True,
        }
    )
    settings = run(app.get_managed_bot_access_settings(77))
    assert isinstance(settings, BotAccessSettings)
    assert settings.is_access_restricted is True
    assert settings.added_users is not None
    assert [user.id for user in settings.added_users] == [42]
    assert native.last("get_bot_access_settings").args == {"user_id": 77}

    assert run(app.set_managed_bot_access_settings(77, True, [42, 43])) is True
    assert native.last("edit_bot_access_settings").args == {
        "user_id": 77,
        "restricted": True,
        "added_user_ids": [42, 43],
    }
    run(app.set_managed_bot_access_settings(77, False, [42]))
    assert native.last("edit_bot_access_settings").args["added_user_ids"] is None


def test_save_prepared_inline_message():
    app, native = _client(
        {"save_prepared_inline_message": {"id": "p1", "expiration_date": 1750000000}}
    )
    result = InlineQueryResultArticle("Hi", InputTextMessageContent("Hello"), id="r1")
    prepared = run(
        app.save_prepared_inline_message(42, result, allow_user_chats=True, allow_group_chats=True)
    )
    assert isinstance(prepared, PreparedInlineMessage)
    assert prepared.id == "p1"
    assert prepared.expiration_date == datetime.fromtimestamp(1750000000)
    call = native.last("save_prepared_inline_message").args
    assert call["user_id"] == 42
    assert call["chat_types"] == ["users", "groups"]
    assert call["result"]["id"] == "r1"


def test_save_prepared_keyboard_button():
    app, native = _client({"request_web_view_button": "b1"})
    button = KeyboardButton("Pick", request_users=KeyboardButtonRequestUsers(5))
    prepared = run(app.save_prepared_keyboard_button(42, button))
    assert isinstance(prepared, PreparedKeyboardButton) and prepared.id == "b1"
    call = native.last("request_web_view_button").args
    assert call["user_id"] == 42
    assert call["button"]["text"] == "Pick"
    assert call["button"]["request_users"]["request_id"] == 5
