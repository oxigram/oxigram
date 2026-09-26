"""Callback queries and inline queries end-to-end through the fake native."""

from __future__ import annotations

import asyncio

import oxigram._fakenative as fakenative
import pytest
from conftest import DEFAULT_SCRIPT, set_script
from oxigram import Client, filters
from oxigram.types import (
    CallbackQuery,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
)


@pytest.fixture(autouse=True)
def isolated_script(tmp_path):
    set_script([], path=tmp_path / "script.jsonl")
    yield
    set_script([], path=DEFAULT_SCRIPT)


def make_client(tmp_path):
    app = Client(
        "t_cq", api_id=1, api_hash="h", bot_token="1:fake", workdir=str(tmp_path), workers=1
    )
    return app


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


# -- parsing ------------------------------------------------------------------


def test_callback_query_parses(tmp_path):
    app = make_client(tmp_path)
    cq = CallbackQuery._from_dict(app, callback_envelope()["callback_query"])
    assert isinstance(cq, CallbackQuery)
    assert cq.id == 77
    assert cq.data == "pick"
    assert cq.from_user.id == 222
    assert cq.chat.type is not None
    assert cq.message.chat.id == -100123
    assert cq.message.id == 5


def test_inline_query_parses(tmp_path):
    app = make_client(tmp_path)
    iq = InlineQuery._from_dict(app, inline_envelope()["inline_query"])
    assert isinstance(iq, InlineQuery)
    assert iq.query == "what is 2+2"
    assert iq.from_user.language_code == "en"


# -- dispatch -------------------------------------------------------------------


def run_bot(app, script, tmp_path):
    set_script(script, path=tmp_path / "script.jsonl")
    asyncio.run(app._run_drained())


def test_callback_handler_fires_and_answers(tmp_path):
    app = make_client(tmp_path)
    seen = []

    @app.on_callback_query(filters.regex(r"^pick"))
    async def pick(client, callback_query):
        seen.append(callback_query.data)
        await callback_query.answer("picked", show_alert=True)
        edited = await callback_query.edit_message_text("done!")
        seen.append((edited.id, edited.text, edited.chat.id))

    run_bot(app, [callback_envelope()], tmp_path)

    assert seen == ["pick", (5, "done!", -100123)]
    answers = [r for r in fakenative.SENT if r["method"] == "answer_callback_query"]
    assert answers and answers[0]["text"] == "picked" and answers[0]["show_alert"] is True
    edits = [r for r in fakenative.SENT if r["method"] == "edit_message_text"]
    assert edits and edits[0]["text"] == "done!" and edits[0]["chat_id"] == -100123


def test_inline_handler_fires_and_answers(tmp_path):
    app = make_client(tmp_path)
    seen = []

    @app.on_inline_query()
    async def calc(client, inline_query):
        seen.append(inline_query.query)
        await inline_query.answer(
            [
                InlineQueryResultArticle(
                    title="4",
                    description="the answer",
                    input_message_content=InputTextMessageContent("4", parse_mode="html"),
                )
            ]
        )

    run_bot(app, [inline_envelope()], tmp_path)

    assert seen == ["what is 2+2"]
    answers = [r for r in fakenative.SENT if r["method"] == "answer_inline_query"]
    assert answers and answers[0]["query_id"] == 88
    results = answers[0]["results"]
    assert results[0]["title"] == "4"
    assert results[0]["message_text"] == "4"
    assert results[0]["parse_mode"] == "html"


def test_inline_results_honor_default_parse_mode(tmp_path):
    app = make_client(tmp_path)
    app.parse_mode = "markdown"

    result = InlineQueryResultArticle(
        title="T", input_message_content=InputTextMessageContent("hi")
    )
    payload = result._to_result_dict(app.parse_mode)
    assert payload["parse_mode"] == "markdown"
