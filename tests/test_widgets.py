"""HTML widgets, past Pyrogram 2.0.106: widget messages, sending and
editing them, and the queries widgets send to the bot."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder, envelope
from oxigram import filters, raw
from oxigram.enums import MessageMediaType
from oxigram.handlers import RawUpdateHandler
from oxigram.types import (
    ExternalReplyInfo,
    InlineQueryResultArticle,
    InputSharedWidgetMessageContent,
    InputWidgetMessageContent,
    Message,
    ProfileWidgetQuery,
    SharedWidgetQuery,
    TonWalletCard,
    Widget,
    WidgetQuery,
    WidgetQueryTypeData,
    WidgetQueryTypeSentTransaction,
    WidgetQueryTypeSignData,
)
from test_message_effects import run

WIDGET = {
    "id": "99",
    "width": 320,
    "height": None,
    "html": "<b>hi</b>",
    "public_data": '{"n":1}',
    "chat_data": None,
}


def message(cls=oxigram.Client, **fields):
    app = cls("t_widgets", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update({"text": None, **fields})
    return app, Message._from_dict(app, data)


def test_widget_messages():
    app, msg = message(media="widget", widget=WIDGET, caption="look")
    assert msg.media is MessageMediaType.WIDGET
    assert isinstance(msg.widget, Widget)
    assert (msg.widget.id, msg.widget.width, msg.widget.height) == ("99", 320, None)
    assert (msg.widget.html, msg.widget.public_data, msg.widget.chat_data) == (
        "<b>hi</b>",
        '{"n":1}',
        None,
    )
    assert msg.caption == "look"
    assert asyncio.run(filters.widget(app, msg))
    assert asyncio.run(filters.media(app, msg))

    app, plain = message(text="hi")
    assert plain.widget is None
    assert not asyncio.run(filters.widget(app, plain))


def test_external_replies_carry_the_widget():
    reply = ExternalReplyInfo._from_dict(
        None, {"origin": None, "media": "widget", "widget": WIDGET, "has_media_spoiler": False}
    )
    assert reply is not None
    assert reply.media is MessageMediaType.WIDGET
    assert reply.widget is not None
    assert reply.widget.html == "<b>hi</b>"


def test_shims_see_a_widget_message_as_text():
    _, msg = message(pyrogram.Client, media="widget", widget=WIDGET, caption="look")
    assert msg.media is None
    assert (msg.text, msg.caption) == ("look", None)


def _client(reply=None):
    app = oxigram.Client("t_widget_send", api_id=1, api_hash="h", workers=1)
    sent = envelope("")["message"]
    native = NativeRecorder(default=reply if reply is not None else sent)
    object.__setattr__(app, "_client", native)
    return app, native


def test_send_widget():
    app, native = _client()
    message = run(
        app.send_widget(
            111,
            "<b>w</b>",
            height=120,
            public_data="p",
            caption="**hey**",
            show_caption_above_media=True,
            allow_queries=True,
            protect_content=True,
        )
    )
    assert isinstance(message, Message)
    assert native.last("send_widget").args == {
        "chat_id": 111,
        "widget": {
            "html": "<b>w</b>",
            "width": None,
            "height": 120,
            "public_data": "p",
            "chat_data": None,
            "allow_queries": True,
            "is_shared": False,
        },
        "caption": "hey",
        "entities": [{"type": "bold", "offset": 0, "length": 3}],
        "send_options": {"protect_content": True, "invert_media": True},
        "reply_markup": None,
    }


def test_send_shared_widget():
    app, native = _client()
    run(app.send_shared_widget(111, "987654321987", chat_data="c"))
    assert native.last("send_widget").args == {
        "chat_id": 111,
        "widget": {"widget_id": 987654321987, "chat_data": "c"},
        "caption": "",
        "entities": None,
        "send_options": None,
        "reply_markup": None,
    }


def test_edit_widget_data():
    app, native = _client(reply=True)
    assert run(app.edit_message_widget_data(111, 5, chat_data=""))
    assert native.last("edit_message_widget_data").args == {
        "chat_id": 111,
        "message_id": 5,
        "public_data": None,
        "chat_data": "",
    }
    assert run(app.edit_message_widget_data(inline_message_id="AAA", public_data="p"))
    assert native.last("edit_inline_widget_data").args == {
        "inline_message_id": "AAA",
        "public_data": "p",
        "chat_data": None,
    }
    with pytest.raises(ValueError, match="inline_message_id"):
        run(app.edit_message_widget_data(111))

    assert run(app.edit_shared_widget_data("42", "{}", cache_time=10))
    assert native.last("edit_widget_data").args == {
        "widget_id": 42,
        "public_data": "{}",
        "cache_time": 10,
    }


def test_inline_results_send_widgets():
    app, native = _client(reply=True)
    new = InputWidgetMessageContent("<i>x</i>", width=300, caption="c", is_shared=True)
    shared = InputSharedWidgetMessageContent("7", show_caption_above_media=True)
    run(
        app.answer_inline_query(
            "5",
            [
                InlineQueryResultArticle("New", new, id="r1"),
                InlineQueryResultArticle("Shared", shared, id="r2"),
            ],
        )
    )
    first, second = native.last("answer_inline_query").args["results"]
    assert first["send_message"] == {
        "kind": "widget",
        "html": "<i>x</i>",
        "width": 300,
        "height": None,
        "public_data": None,
        "chat_data": None,
        "allow_queries": False,
        "is_shared": True,
        "message": "c",
        "entities": None,
        "invert_media": False,
        "reply_markup": None,
    }
    assert second["send_message"] == {
        "kind": "widget",
        "widget_id": 7,
        "chat_data": None,
        "message": "",
        "entities": None,
        "invert_media": True,
        "reply_markup": None,
    }


USER = {"v": 1, "id": 42, "is_bot": False, "first_name": "Alice"}
WALLET = {"address": "UQabc", "amount": "15", "public_key": "dead", "state_init": "+/8="}
WIDGET_QUERY = {
    "type": "widget_query",
    "widget_query": {
        "id": "901",
        "from_user": USER,
        "chat": {"v": 1, "id": 42, "type": "private", "first_name": "Alice"},
        "message_id": 3,
        "inline_message_id": None,
        "chat_instance": "-9",
        "chat_type": None,
        "type": {
            "type": "data",
            "wallet_card": {"address": "UQc", "amount": "5", "stickers": []},
        },
        "data": "tap",
        "widget_id": None,
    },
}
SHARED_QUERY = {
    "type": "shared_widget_query",
    "shared_widget_query": {
        "id": "902",
        "from_user": USER,
        "type": {"type": "sign_data", "wallet": WALLET, "sign_data": '{"t":1}'},
        "data": "x",
        "widget_id": "77",
    },
}
PROFILE_QUERY = {
    "type": "profile_widget_query",
    "profile_widget_query": {
        "id": "903",
        "from_user": USER,
        "type": {
            "type": "sent_transaction",
            "wallet": {"address": "UQx", "amount": "0"},
            "msg_hash": "h",
        },
        "data": "",
    },
}
RAW_TL = {"raw": raw.types.UpdateConfig().write()}


def process(app, update):
    asyncio.run(app.dispatcher._process({"v": 1, **update, **RAW_TL}))


def test_widget_queries_reach_their_handler_and_answer():
    app, native = _client(reply=True)
    seen = []

    @app.on_widget_query()
    async def on_query(client, query):
        seen.append(query)
        await query.answer('{"ok":1}')

    process(app, WIDGET_QUERY)
    (query,) = seen
    assert isinstance(query, WidgetQuery)
    assert (query.id, query.from_user.id, query.chat.id, query.message_id) == ("901", 42, 42, 3)
    assert (query.chat_instance, query.data, query.widget_id) == ("-9", "tap", None)
    assert isinstance(query.type, WidgetQueryTypeData)
    assert isinstance(query.type.wallet_card, TonWalletCard)
    assert query.type.wallet_card.address == "UQc"
    assert native.last("answer_widget_query").args == {"query_id": 901, "data": '{"ok":1}'}


def test_shared_and_profile_widget_queries():
    app, native = _client(reply=True)
    seen = []

    @app.on_shared_widget_query()
    async def shared(client, query):
        seen.append(query)
        await query.answer()

    @app.on_profile_widget_query(group=1)
    async def profile(client, query):
        seen.append(query)

    process(app, SHARED_QUERY)
    process(app, PROFILE_QUERY)
    shared_query, profile_query = seen
    assert isinstance(shared_query, SharedWidgetQuery)
    assert shared_query.widget_id == "77"
    assert isinstance(shared_query.type, WidgetQueryTypeSignData)
    assert shared_query.type.sign_data == '{"t":1}'
    wallet = shared_query.type.wallet
    assert (wallet.address, wallet.amount, wallet.public_key, wallet.state_init) == (
        "UQabc",
        "15",
        "dead",
        "+/8=",
    )
    assert native.last("answer_widget_query").args == {"query_id": 902, "data": None}

    assert isinstance(profile_query, ProfileWidgetQuery)
    assert isinstance(profile_query.type, WidgetQueryTypeSentTransaction)
    assert profile_query.type.msg_hash == "h"
    assert profile_query.type.wallet.public_key is None

    assert run(app.answer_widget_query("5", "d"))
    assert native.last("answer_widget_query").args == {"query_id": 5, "data": "d"}


def test_shim_clients_get_widget_queries_as_raw_updates_only():
    app = pyrogram.Client("t_widget_queries", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append(update)

    async def other(client, update):
        seen.append(update)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.CallbackQueryHandler(other), group=1)
    for update in (WIDGET_QUERY, SHARED_QUERY, PROFILE_QUERY):
        process(app, update)
    assert len(seen) == 3  # the raw handler, once each
    assert not hasattr(pyrogram.handlers, "WidgetQueryHandler")
