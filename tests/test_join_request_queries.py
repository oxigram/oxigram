"""Join request queries, past Pyrogram 2.0.106: ChatJoinRequest.query_id,
Client.answer_chat_join_request_query and
Client.send_chat_join_request_web_app."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram import types
from oxigram.handlers import ChatJoinRequestHandler
from test_message_effects import run
from test_update_handlers import collect, make_client, process


def _client():
    app = oxigram.Client("t_join_request_queries", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"set_join_chat_results": True})
    object.__setattr__(app, "_client", native)
    return app, native


def test_join_requests_carry_their_query_id():
    app = make_client()
    seen = collect(app, ChatJoinRequestHandler)
    request = {
        "chat": {"id": -1001, "type": "supergroup"},
        "from_user": {"id": 6, "first_name": "Bo"},
        "date": 10,
        "invite_link": None,
    }
    process(app, {"type": "chat_join_request", "chat_join_request": request})
    process(
        app,
        {"type": "chat_join_request", "chat_join_request": {**request, "query_id": "9001"}},
    )
    plain, query = seen
    assert isinstance(query, types.ChatJoinRequest)
    assert plain.query_id is None
    assert query.query_id == "9001"


def test_answer_chat_join_request_query():
    app, native = _client()
    assert run(app.answer_chat_join_request_query("9001", " Approve ")) is True
    assert native.last("set_join_chat_results").args == {
        "query_id": 9001,
        "result": "approve",
        "web_app_url": None,
    }
    run(app.answer_chat_join_request_query(9001, "queue"))
    assert native.last("set_join_chat_results").args["result"] == "queue"
    with pytest.raises(ValueError):
        run(app.answer_chat_join_request_query("9001", "maybe"))


def test_send_chat_join_request_web_app():
    app, native = _client()
    assert run(app.send_chat_join_request_web_app("9001", "https://a.example/app")) is True
    assert native.last("set_join_chat_results").args == {
        "query_id": 9001,
        "result": None,
        "web_app_url": "https://a.example/app",
    }
