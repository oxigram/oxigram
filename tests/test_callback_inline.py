"""CallbackQuery and InlineQuery built from native schema envelopes."""

from __future__ import annotations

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


def callback_envelope(data="pick", chat_id=-100123, message_id=5, query_id=77):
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


def inline_envelope(query="what is 2+2", query_id=88):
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
    assert cq.id == 77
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


def test_inline_results_honor_default_parse_mode():
    app = make_client()
    app.parse_mode = "markdown"

    result = InlineQueryResultArticle(
        title="T", input_message_content=InputTextMessageContent("hi")
    )
    payload = result._to_result_dict(app.parse_mode)
    assert payload["parse_mode"] == "markdown"
