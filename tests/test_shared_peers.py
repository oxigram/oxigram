"""Requesting users and chats through a reply keyboard, past Pyrogram
2.0.106: the request buttons, and the ``users_shared`` / ``chat_shared``
service messages, which the shims' clients do not see as service messages."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageServiceType
from oxigram.types import (
    ChatPrivileges,
    KeyboardButton,
    KeyboardButtonRequestChat,
    KeyboardButtonRequestUsers,
    Message,
    ReplyKeyboardMarkup,
)


def test_request_buttons_serialize():
    markup = ReplyKeyboardMarkup(
        [
            [
                KeyboardButton(
                    "pick",
                    request_users=KeyboardButtonRequestUsers(
                        1, user_is_bot=False, max_quantity=3, request_username=True
                    ),
                ),
                KeyboardButton(
                    "channel",
                    request_chat=KeyboardButtonRequestChat(
                        2,
                        chat_is_channel=True,
                        user_administrator_rights=ChatPrivileges(can_post_messages=True),
                    ),
                ),
            ]
        ]
    )
    users, chat = markup._to_native()["rows"][0]
    assert users["request_users"]["max_quantity"] == 3
    assert users["request_users"]["user_is_bot"] is False
    assert users["request_users"]["request_username"] is True
    assert chat["request_chat"]["chat_is_channel"] is True
    assert chat["request_chat"]["user_administrator_rights"]["can_post_messages"] is True
    assert chat["request_chat"]["bot_administrator_rights"] is None


def test_received_request_buttons():
    button = KeyboardButton._from_dict(
        {"text": "pick", "request_users": {"request_id": 4, "max_quantity": 2}}
    )
    assert button.request_users is not None
    assert (button.request_users.request_id, button.request_users.max_quantity) == (4, 2)


def shared(cls=oxigram.Client, **fields):
    app = cls("t_shared", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update(text=None, **fields)
    return app, Message._from_dict(app, data)


def test_users_shared():
    app, message = shared(
        service="users_shared",
        users_shared={
            "request_id": 1,
            "users": [{"user_id": 7, "first_name": "Ann", "username": "ann"}],
        },
    )
    assert message.service is MessageServiceType.USERS_SHARED
    assert message.users_shared is not None
    (user,) = message.users_shared.users
    assert (user.user_id, user.first_name, user.username) == (7, "Ann", "ann")
    assert asyncio.run(filters.users_shared(app, message))
    assert not asyncio.run(filters.chat_shared(app, message))


def test_chat_shared():
    _, message = shared(
        service="chat_shared",
        chat_shared={"request_id": 2, "chat_id": -1005, "title": "News"},
    )
    assert message.service is MessageServiceType.CHAT_SHARED
    assert message.chat_shared is not None
    assert (message.chat_shared.chat_id, message.chat_shared.title) == (-1005, "News")


def test_the_shims_see_no_new_service_kind():
    _, message = shared(
        pyrogram.Client,
        service="users_shared",
        users_shared={"request_id": 1, "users": [{"user_id": 7}]},
    )
    assert message.service is None
