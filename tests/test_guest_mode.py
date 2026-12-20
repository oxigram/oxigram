"""Guest mode (Bot API 10.0, past Pyrogram 2.0.106): messages that summon
the bot in chats it is not a member of reach ``on_guest_message`` only, the
bot answers them with ``Client.answer_guest_query``, and a guest bot's
replies name their caller. A shim's client gets guest messages as raw
updates only."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import NativeRecorder, envelope
from oxigram import raw
from oxigram.handlers import MessageHandler, RawUpdateHandler
from oxigram.types import (
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message,
    SentGuestMessage,
)
from test_message_effects import run

RAW_TL = {"raw": raw.types.UpdateConfig().write()}


def guest_message(reply=True):
    message = envelope(
        "@helper_bot what's this?",
        chat_id=-1007,
        chat_type="supergroup",
        message_id=5,
        reply_to_message_id=4 if reply else None,
    )["message"]
    message["guest_query_id"] = "123"
    references = []
    if reply:
        references.append(
            envelope("a photo", chat_id=-1007, chat_type="supergroup", message_id=4)["message"]
        )
    return {"type": "guest_message", "message": message, "reference_messages": references}


def process(app, update):
    asyncio.run(app.dispatcher._process({"v": 1, **update, **RAW_TL}))


def test_guest_messages_reach_only_their_handler():
    app = oxigram.Client("t_guest", api_id=1, api_hash="h", workers=1)
    seen = []
    messages = []

    @app.on_guest_message()
    async def summoned(client, message):
        seen.append(message)

    app.add_handler(MessageHandler(lambda c, m: messages.append(m)), group=1)
    process(app, guest_message())
    (message,) = seen
    assert messages == []
    assert isinstance(message, Message)
    assert (message.id, message.guest_query_id) == (5, "123")
    assert (message.reply_to_message.id, message.reply_to_message.text) == (4, "a photo")
    assert message.reply_to_message.guest_query_id is None
    # guest messages live in a chat the bot can't read: never cached
    assert app.message_cache[(-1007, 5)] is None

    seen.clear()
    process(app, guest_message(reply=False))
    assert seen[0].reply_to_message is None


def test_shim_clients_get_them_as_raw_updates_only():
    app = pyrogram.Client("t_guest", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append("raw")

    async def message_callback(client, message):
        seen.append(message)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.MessageHandler(message_callback), group=1)
    app.add_handler(pyrogram.handlers.EditedMessageHandler(message_callback), group=2)
    process(app, guest_message())
    assert seen == ["raw"]  # the raw handler only; no Pyrogram handler
    assert not hasattr(pyrogram.handlers, "GuestMessageHandler")


def test_answer_guest_query():
    app = oxigram.Client("t_guest", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"answer_guest_query": "AQAAAAIAAAA"})
    object.__setattr__(app, "_client", native)
    sent = run(
        app.answer_guest_query(
            "123", InlineQueryResultArticle("Reply", InputTextMessageContent("Hi!"), id="r1")
        )
    )
    assert isinstance(sent, SentGuestMessage)
    assert sent.inline_message_id == "AQAAAAIAAAA"
    call = native.last("answer_guest_query")
    assert call["guest_query_id"] == 123
    assert call["result"]["id"] == "r1"


def test_guest_bot_replies_name_their_caller():
    data = envelope("an answer", chat_id=-1007, chat_type="supergroup")["message"]
    data["guest_bot_caller_user"] = {"v": 1, "id": 9, "is_bot": False, "first_name": "Bob"}
    message = Message._from_dict(None, data)
    assert message.guest_bot_caller_user.id == 9
    assert message.guest_bot_caller_chat is None
    data["guest_bot_caller_user"] = None
    data["guest_bot_caller_chat"] = {"v": 1, "id": -1005, "type": "channel", "title": "News"}
    message = Message._from_dict(None, data)
    assert (message.guest_bot_caller_user, message.guest_bot_caller_chat.id) == (None, -1005)
