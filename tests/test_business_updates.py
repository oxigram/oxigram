"""Business connection updates (past Pyrogram 2.0.106): connections, the
messages of connected business accounts and their deletions reach their own
handlers only; a shim's client, which has none of them, gets them as raw
updates alone."""

from __future__ import annotations

import asyncio
import inspect

import oxigram
import pyrogram
from conftest import NativeRecorder, envelope
from oxigram import raw
from oxigram.handlers import (
    BusinessMessageHandler,
    DeletedBusinessMessagesHandler,
    EditedBusinessMessageHandler,
    MessageHandler,
    RawUpdateHandler,
)
from oxigram.types import BusinessConnection, BusinessMessagesDeleted, Message

USER = {"v": 1, "id": 42, "is_bot": False, "first_name": "Alice"}
CONNECTION = {
    "v": 1,
    "id": "abc",
    "user": USER,
    "user_chat_id": 42,
    "date": 1750000000,
    "rights": {"v": 1, "can_reply": True, "can_manage_stories": True},
    "is_enabled": True,
}


def business_message(update_type="business_message", reply=True):
    message = envelope("hi", chat_id=42, sender_id=42, message_id=7)["message"]
    message["business_connection_id"] = "abc"
    replied = None
    if reply:
        replied = envelope("hello", chat_id=42, sender_id=1, message_id=6)["message"]
        replied["business_connection_id"] = "abc"
    return {"type": update_type, "message": message, "reply_to_message": replied}


DELETED = {
    "type": "deleted_business_messages",
    "deleted_business_messages": {
        "business_connection_id": "abc",
        "chat": {"v": 1, "id": 42, "type": "private", "first_name": "Alice"},
        "message_ids": [3, 4],
    },
}


# The core attaches the raw TL while a raw handler is registered; any
# update serves as a stand-in here.
RAW_TL = {"raw": raw.types.UpdateConfig().write()}


def process(app, update):
    asyncio.run(app.dispatcher._process({"v": 1, **update, **RAW_TL}))


def run(value):
    """Await a coroutine; a method called outside a loop already ran
    synchronously (see `oxigram.sync`) and is its own result."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def collect(app, handler_cls):
    seen = []

    async def callback(client, update):
        seen.append(update)

    app.add_handler(handler_cls(callback))
    return seen


def test_connections_reach_their_handler():
    app = oxigram.Client("t_business", api_id=1, api_hash="h", workers=1)
    seen = []

    @app.on_business_connection()
    async def connected(client, connection):
        seen.append(connection)

    process(app, {"type": "business_connection", "business_connection": CONNECTION})
    (connection,) = seen
    assert isinstance(connection, BusinessConnection)
    assert (connection.id, connection.user.id, connection.user_chat_id) == ("abc", 42, 42)
    assert connection.is_enabled is True
    assert connection.date is not None
    assert connection.rights.can_reply is True
    assert connection.rights.can_manage_stories is True
    assert connection.rights.can_edit_bio is False


def test_business_messages_reach_only_their_handler():
    app = oxigram.Client("t_business", api_id=1, api_hash="h", workers=1)
    messages = collect(app, MessageHandler)
    business = collect(app, BusinessMessageHandler)
    edited = collect(app, EditedBusinessMessageHandler)
    process(app, business_message())
    assert messages == [] and edited == []
    (message,) = business
    assert isinstance(message, Message)
    assert (message.id, message.text, message.business_connection_id) == (7, "hi", "abc")
    assert message.reply_to_message.id == 6
    assert message.reply_to_message.business_connection_id == "abc"
    # business messages live in the account's chats: they stay out of the cache
    assert app.message_cache[(42, 7)] is None


def test_edited_business_messages_reach_their_decorator():
    app = oxigram.Client("t_business", api_id=1, api_hash="h", workers=1)
    seen = []

    @app.on_edited_business_message(oxigram.filters.text)
    async def edited(client, message):
        seen.append(message)

    process(app, business_message("edited_business_message", reply=False))
    (message,) = seen
    assert message.business_connection_id == "abc"
    assert message.reply_to_message is None


def test_deleted_business_messages_reach_their_handler():
    app = oxigram.Client("t_business", api_id=1, api_hash="h", workers=1)
    seen = collect(app, DeletedBusinessMessagesHandler)
    process(app, DELETED)
    (update,) = seen
    assert isinstance(update, BusinessMessagesDeleted)
    assert (update.business_connection_id, update.chat.id, update.message_ids) == (
        "abc",
        42,
        [3, 4],
    )


def test_shim_clients_get_them_as_raw_updates_only():
    app = pyrogram.Client("t_business", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append(update)

    async def message_callback(client, message):
        seen.append(message)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.MessageHandler(message_callback), group=1)
    app.add_handler(pyrogram.handlers.EditedMessageHandler(message_callback), group=2)
    app.add_handler(pyrogram.handlers.DeletedMessagesHandler(message_callback), group=3)
    process(app, business_message())
    process(app, business_message("edited_business_message"))
    process(app, DELETED)
    process(app, {"type": "business_connection", "business_connection": CONNECTION})
    assert len(seen) == 4  # the raw handler, once each; no Pyrogram handler
    assert not hasattr(pyrogram.handlers, "BusinessMessageHandler")


def test_get_business_connection():
    app = oxigram.Client("t_business", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"get_business_connection": CONNECTION})
    object.__setattr__(app, "_client", native)
    connection = run(app.get_business_connection("abc"))
    assert native.last("get_business_connection")["business_connection_id"] == "abc"
    assert isinstance(connection, BusinessConnection)
    assert connection.user.first_name == "Alice"
