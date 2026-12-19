"""CallbackQuery and InlineQuery built from native schema envelopes."""

from __future__ import annotations

from conftest import NativeRecorder
from oxigram import Client
from oxigram.types import (
    CallbackQuery,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
)


def make_client():
    """A client that is never started — just config and bound-method context."""
    return Client("t_cq", api_id=1, api_hash="h", workers=1)


def callback_envelope(data="pick", chat_id=-100123, message_id=5, query_id="77"):
    return {
        "v": 1,
        "type": "callback_query",
        "callback_query": {
            "v": 1,
            "id": query_id,
            "from_user": {
                "v": 1,
                "id": 222,
                "is_bot": False,
                "is_self": False,
                "first_name": "Alice",
                "last_name": None,
                "username": "alice",
            },
            "chat": {
                "v": 1,
                "id": chat_id,
                "type": "supergroup",
                "title": "Chat",
                "username": "chat",
            },
            "message_id": message_id,
            "data": data,
        },
    }


def inline_envelope(query="what is 2+2", query_id="88"):
    return {
        "v": 1,
        "type": "inline_query",
        "inline_query": {
            "v": 1,
            "id": query_id,
            "from_user": {
                "v": 1,
                "id": 222,
                "is_bot": False,
                "is_self": False,
                "first_name": "Alice",
                "last_name": None,
                "username": "alice",
                "language_code": "en",
            },
            "query": query,
            "offset": "",
        },
    }


def test_callback_query_parses():
    app = make_client()
    cq = CallbackQuery._from_dict(app, callback_envelope()["callback_query"])
    assert isinstance(cq, CallbackQuery)
    assert cq.id == "77"
    assert cq.data == "pick"
    assert cq.from_user.id == 222
    assert cq.chat.type is not None
    assert cq.message.chat.id == -100123
    assert cq.message.id == 5


def test_inline_query_parses():
    app = make_client()
    iq = InlineQuery._from_dict(app, inline_envelope()["inline_query"])
    assert isinstance(iq, InlineQuery)
    assert iq.query == "what is 2+2"
    assert iq.from_user.language_code == "en"


def test_inline_article_text_is_parsed_client_side():
    import asyncio
    import json

    from oxigram.enums import ParseMode

    app = make_client()
    native = NativeRecorder()
    app._client = native

    results = [
        InlineQueryResultArticle(
            title="T", id="r1", input_message_content=InputTextMessageContent("**hi** there")
        ),
        InlineQueryResultArticle(
            title="U",
            input_message_content=InputTextMessageContent(
                "&lt;b&gt;x&lt;/b&gt;", parse_mode=ParseMode.HTML, disable_web_page_preview=True
            ),
        ),
    ]
    asyncio.run(app.answer_inline_query("5", results))

    call = native.calls[0]
    assert call.name == "answer_inline_query"
    payload = json.loads(call["results_json"])
    assert payload[0]["id"] == "r1"
    assert payload[0]["message_text"] == "hi there"
    assert payload[0]["entities"] == [{"type": "bold", "offset": 0, "length": 2}]
    # escaped markup stays literal text: nothing downstream re-parses it
    assert payload[1]["message_text"] == "<b>x</b>"
    assert payload[1]["entities"] is None
    assert payload[1]["no_webpage"] is True
    assert "parse_mode" not in payload[1]


def test_callback_query_keeps_binary_data_and_inline_ids():
    payload = callback_envelope()["callback_query"]
    del payload["data"]
    payload.update(
        data_b64="_wA",
        message_id=None,
        chat=None,
        inline_message_id="AgAAABXNWwcAAAAA1v________8",
        chat_instance="-5",
    )
    cq = CallbackQuery._from_dict(make_client(), payload)
    assert cq.data == b"\xff\x00"
    assert cq.inline_message_id == "AgAAABXNWwcAAAAA1v________8"
    assert cq.chat_instance == "-5"


def test_answers_use_pyrogram_parameter_names():
    import asyncio

    from conftest import NativeRecorder

    app = make_client()
    native = NativeRecorder()
    app._client = native

    cq = CallbackQuery._from_dict(app, callback_envelope()["callback_query"])
    asyncio.run(cq.answer("done", show_alert=True))
    assert native.last("answer_callback_query")["query_id"] == 77
    assert native.last("answer_callback_query")["show_alert"] is True

    iq = InlineQuery._from_dict(app, inline_envelope()["inline_query"])
    asyncio.run(iq.answer([], is_gallery=True))
    call = native.last("answer_inline_query")
    assert (call["query_id"], call["cache_time"], call["is_gallery"]) == (88, 300, True)


def test_queries_are_updates_with_propagation_control():
    import pytest
    from oxigram import ContinuePropagation, StopPropagation
    from oxigram.types import Update

    app = make_client()
    queries = [
        CallbackQuery._from_dict(app, callback_envelope()["callback_query"]),
        InlineQuery._from_dict(app, inline_envelope()["inline_query"]),
    ]
    for query in queries:
        assert isinstance(query, Update)
        assert query.matches is None
        with pytest.raises(StopPropagation):
            query.stop_propagation()
        with pytest.raises(ContinuePropagation):
            query.continue_propagation()
