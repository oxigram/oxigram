"""Ephemeral messages (Bot API 10.2-10.4, past Pyrogram 2.0.106): sending
them with ``ephemeral_message_parameters``, replying to them, editing and
deleting them, ephemeral bot commands, and the updates that bring them,
which reach an oxigram client's message and callback query handlers and a
shim's client's raw handlers only."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import NativeRecorder, envelope
from oxigram import raw
from oxigram.handlers import (
    CallbackQueryHandler,
    EditedMessageHandler,
    MessageHandler,
    RawUpdateHandler,
)
from oxigram.types import (
    BotCommand,
    CallbackQuery,
    EphemeralMessageParameters,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Message,
    ReplyParameters,
)
from test_message_effects import run

RAW_TL = {"raw": raw.types.UpdateConfig().write()}
RECEIVER = {"v": 1, "id": 42, "is_bot": False, "first_name": "Alice"}


def ephemeral_message(text="psst"):
    message = envelope(text, chat_id=-1007, chat_type="supergroup", sender_id=7)["message"]
    message.update(id=None, ephemeral_message_id=3, receiver_user=RECEIVER)
    return message


def _client(replies=None, default=None):
    app = oxigram.Client("t_ephemeral", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies, default=default)
    object.__setattr__(app, "_client", native)
    return app, native


def process(app, update):
    asyncio.run(app.dispatcher._process({"v": 1, **update, **RAW_TL}))


def test_send_message_as_an_ephemeral_message():
    app, native = _client(default=ephemeral_message())
    message = run(
        app.send_message(
            -1007,
            "psst",
            ephemeral_message_parameters=EphemeralMessageParameters(
                42, callback_query_id="99", replace_callback_query_message=True
            ),
        )
    )
    assert native.last("send_message").options == {
        "ephemeral": {
            "receiver_user_id": 42,
            "callback_query_id": 99,
            "replace_callback_query_message": True,
        }
    }
    assert isinstance(message, Message)
    assert (message.id, message.ephemeral_message_id) == (None, 3)
    assert message.receiver_user.id == 42
    # ephemeral messages have no id: they stay out of the message cache
    assert app.message_cache[(-1007, None)] is None


def test_media_senders_take_ephemeral_parameters():
    app, native = _client(default=ephemeral_message())
    parameters = EphemeralMessageParameters(callback_query_id="5")
    run(app.send_photo(-1007, "p.jpg", ephemeral_message_parameters=parameters))
    assert native.last("send_photo").options["ephemeral"] == {
        "receiver_user_id": None,
        "callback_query_id": 5,
        "replace_callback_query_message": False,
    }
    run(app.send_location(-1007, 1.0, 2.0, ephemeral_message_parameters=parameters))
    assert native.last("send_location").options["ephemeral"]["callback_query_id"] == 5
    run(app.send_message(-1007, "plain"))
    assert "ephemeral" not in native.last("send_message").options


def test_replies_to_ephemeral_messages():
    app, native = _client(default=ephemeral_message())
    run(app.send_message(-1007, "re", reply_parameters=ReplyParameters(ephemeral_message_id=3)))
    assert native.last("send_message").options["reply_to"]["ephemeral_message_id"] == 3


def test_edit_and_delete_ephemeral_messages():
    app, native = _client(default=True)
    markup = InlineKeyboardMarkup([[InlineKeyboardButton("Again", callback_data="again")]])
    assert run(app.edit_ephemeral_message_text(-1007, 42, 3, "**done**", reply_markup=markup))
    call = native.last("edit_ephemeral_message_text")
    assert (call["chat_id"], call["receiver_user_id"], call["ephemeral_message_id"]) == (
        -1007,
        42,
        3,
    )
    assert (call["text"], call["entities"]) == (
        "done",
        [{"type": "bold", "offset": 0, "length": 4}],
    )
    assert call["reply_markup"] is not None

    run(app.edit_ephemeral_message_caption(-1007, 42, 3, "cap", show_caption_above_media=True))
    call = native.last("edit_ephemeral_message_caption")
    assert (call["caption"], call["invert_media"]) == ("cap", True)

    run(app.edit_ephemeral_message_media(-1007, 42, 3, InputMediaPhoto("p.jpg", caption=None)))
    call = native.last("edit_ephemeral_message_media")
    assert (call["media"], call["media_meta"]["kind"], call["caption"]) == ("p.jpg", "photo", None)

    run(app.edit_ephemeral_message_reply_markup(-1007, 42, 3))
    assert native.last("edit_ephemeral_message_reply_markup")["reply_markup"] is None

    assert run(app.delete_ephemeral_message(-1007, 42, 3))
    assert native.last("delete_ephemeral_message").args == {
        "chat_id": -1007,
        "receiver_user_id": 42,
        "ephemeral_message_id": 3,
    }


def test_ephemeral_bot_commands():
    assert BotCommand("start", "Start", is_ephemeral=True)._to_dict() == {
        "command": "start",
        "description": "Start",
        "is_ephemeral": True,
    }
    assert BotCommand("start", "Start")._to_dict() == {"command": "start", "description": "Start"}
    # the flag doesn't take part in comparisons, as Pyrogram's commands have none
    assert BotCommand("start", "Start", is_ephemeral=True) == BotCommand("start", "Start")
    app, _ = _client(
        {"get_bot_commands": [{"command": "hide", "description": "Hidden", "is_ephemeral": True}]}
    )
    (command,) = run(app.get_bot_commands())
    assert command.is_ephemeral is True


def test_ephemeral_updates_reach_message_and_callback_handlers():
    app, native = _client(default=True)
    seen = []

    async def new(client, message):
        seen.append(("new", message))

    async def edited(client, message):
        seen.append(("edited", message))

    app.add_handler(MessageHandler(new))
    app.add_handler(EditedMessageHandler(edited), group=1)

    @app.on_callback_query(group=2)
    async def pressed(client, query):
        seen.append(("query", query))
        await query.edit_message_text("Thanks")

    process(app, {"type": "ephemeral_message", "message": ephemeral_message()})
    process(app, {"type": "edited_ephemeral_message", "message": ephemeral_message("edited")})
    message = ephemeral_message("pick")
    process(
        app,
        {
            "type": "ephemeral_callback_query",
            "callback_query": {
                "v": 1,
                "id": "99",
                "from_user": RECEIVER,
                "chat": message["chat"],
                "chat_instance": "5",
                "message_id": None,
                "data": "more",
            },
            "message": message,
        },
    )
    by_kind = dict(seen)
    new, edited, query = by_kind["new"], by_kind["edited"], by_kind["query"]
    assert (new.ephemeral_message_id, new.receiver_user.id) == (3, 42)
    assert edited.text == "edited"
    assert isinstance(query, CallbackQuery)
    assert (query.data, query.message.text, query.message.ephemeral_message_id) == (
        "more",
        "pick",
        3,
    )
    # the query's edits go through the ephemeral edits
    call = native.last("edit_ephemeral_message_text")
    assert (call["chat_id"], call["receiver_user_id"], call["ephemeral_message_id"]) == (
        -1007,
        42,
        3,
    )
    assert call["text"] == "Thanks"


def test_shim_clients_get_ephemeral_updates_as_raw_only():
    app = pyrogram.Client("t_ephemeral", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append("raw")

    async def callback(client, update):
        seen.append(update)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.MessageHandler(callback), group=1)
    app.add_handler(pyrogram.handlers.EditedMessageHandler(callback), group=2)
    app.add_handler(CallbackQueryHandler(callback), group=3)
    process(app, {"type": "ephemeral_message", "message": ephemeral_message()})
    process(app, {"type": "edited_ephemeral_message", "message": ephemeral_message()})
    process(
        app,
        {
            "type": "ephemeral_callback_query",
            "callback_query": {"v": 1, "id": "1", "from_user": RECEIVER, "data": "x"},
            "message": ephemeral_message(),
        },
    )
    assert seen == ["raw", "raw", "raw"]
