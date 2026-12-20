"""Callback queries from business messages (Bot API 7.5, past Pyrogram
2.0.106): an oxigram client's callback query handlers get them, with the
business connection; a shim's client gets them as raw updates only."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import NativeRecorder, envelope
from oxigram import raw
from oxigram.handlers import CallbackQueryHandler, RawUpdateHandler
from oxigram.types import CallbackQuery

USER = {"v": 1, "id": 42, "is_bot": False, "first_name": "Alice"}
RAW_TL = {"raw": raw.types.UpdateConfig().write()}


def business_callback_query(data="pick"):
    message = envelope("Choose", chat_id=42, sender_id=7, message_id=9)["message"]
    message["business_connection_id"] = "abc"
    replied = envelope("menu?", chat_id=42, sender_id=42, message_id=8)["message"]
    replied["business_connection_id"] = "abc"
    return {
        "type": "business_callback_query",
        "callback_query": {
            "v": 1,
            "id": "99",
            "from_user": USER,
            "chat": message["chat"],
            "chat_instance": "5",
            "message_id": 9,
            "inline_message_id": None,
            "game_short_name": None,
            "data": data,
            "business_connection_id": "abc",
        },
        "message": message,
        "reply_to_message": replied,
    }


def process(app, update):
    asyncio.run(app.dispatcher._process({"v": 1, **update, **RAW_TL}))


def test_business_callback_queries_reach_callback_query_handlers():
    app = oxigram.Client("t_business_cbq", api_id=1, api_hash="h", workers=1)
    edited = envelope("Picked", chat_id=42, sender_id=7, message_id=9)["message"]
    native = NativeRecorder(
        {"edit_message_text": edited, "edit_message_reply_markup": edited}, default=None
    )
    object.__setattr__(app, "_client", native)
    seen = []

    @app.on_callback_query(oxigram.filters.regex("^pick$"))
    async def pressed(client, query):
        seen.append(query)
        await query.answer("ok")
        await query.edit_message_text("Picked")
        await query.edit_message_reply_markup(None)

    process(app, business_callback_query())
    (query,) = seen
    assert isinstance(query, CallbackQuery)
    assert (query.id, query.data, query.from_user.id) == ("99", "pick", 42)
    assert query.business_connection_id == "abc"
    assert (query.message.id, query.message.text) == (9, "Choose")
    assert query.message.business_connection_id == "abc"
    assert query.message.reply_to_message.id == 8
    # the message came with the update: nothing was fetched
    assert not [call for call in native.calls if call.name == "get_messages"]
    assert native.last("answer_callback_query")["query_id"] == 99
    edit = native.last("edit_message_text")
    assert (edit["chat_id"], edit["message_id"], edit["text"]) == (42, 9, "Picked")
    assert edit["business_connection_id"] == "abc"
    assert native.last("edit_message_reply_markup")["business_connection_id"] == "abc"


def test_ordinary_callback_queries_edit_without_a_connection():
    query = CallbackQuery._from_dict(
        None, {"id": "1", "chat": {"v": 1, "id": 42, "type": "private"}, "message_id": 3}
    )
    assert query.business_connection_id is None
    assert query._business() == {}


def test_shim_clients_get_them_as_raw_updates_only():
    app = pyrogram.Client("t_business_cbq", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append("raw")

    async def query_callback(client, query):
        seen.append(query)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.CallbackQueryHandler(query_callback), group=1)
    app.add_handler(CallbackQueryHandler(query_callback), group=2)
    process(app, business_callback_query())
    assert seen == ["raw"]
