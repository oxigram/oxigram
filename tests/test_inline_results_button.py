"""Inline answers past Pyrogram 2.0.106: the results button (a Web App or
a private chat with the bot) and invoice results."""

from __future__ import annotations

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder
from oxigram.types import (
    InlineQuery,
    InlineQueryResultArticle,
    InlineQueryResultsButton,
    InputInvoiceMessageContent,
    LabeledPrice,
    WebAppInfo,
)
from test_message_effects import run

# what Pyrogram's answer_inline_query sent the core before the button existed
LEGACY = {
    "query_id": 5,
    "results": [],
    "cache_time": 300,
    "is_gallery": False,
    "is_personal": False,
    "next_offset": None,
    "switch_pm_text": "Log in",
    "switch_pm_param": "login",
}


def _client(cls=oxigram.Client):
    app = cls("t_inline_button", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=True)
    object.__setattr__(app, "_client", native)
    return app, native


@pytest.mark.parametrize("cls", [oxigram.Client, pyrogram.Client])
def test_switch_pm_calls_stay_as_pyrogram_made_them(cls):
    app, native = _client(cls)
    run(app.answer_inline_query("5", [], switch_pm_text="Log in", switch_pm_parameter="login"))
    assert native.last("answer_inline_query").args == {
        **LEGACY,
        "switch_webview_text": None,
        "switch_webview_url": None,
    }


def test_a_start_parameter_button_is_a_switch_pm_button():
    app, native = _client()
    button = InlineQueryResultsButton("Log in", start_parameter="login")
    assert run(app.answer_inline_query("5", [], button=button)) is True
    assert native.last("answer_inline_query").args == {
        **LEGACY,
        "switch_webview_text": None,
        "switch_webview_url": None,
    }


def test_a_web_app_button_opens_the_web_app():
    app, native = _client()
    button = InlineQueryResultsButton("Open", web_app=WebAppInfo("https://example.org/app"))
    run(app.answer_inline_query("5", [], button=button))
    call = native.last("answer_inline_query").args
    assert (call["switch_pm_text"], call["switch_pm_param"]) == (None, None)
    assert (call["switch_webview_text"], call["switch_webview_url"]) == (
        "Open",
        "https://example.org/app",
    )


def test_buttons_refuse_the_legacy_arguments_and_empty_buttons():
    app, _ = _client()
    button = InlineQueryResultsButton("Log in", start_parameter="login")
    with pytest.raises(ValueError):
        run(app.answer_inline_query("5", [], switch_pm_text="x", button=button))
    with pytest.raises(ValueError):
        run(app.answer_inline_query("5", [], button=InlineQueryResultsButton("Nothing")))


def test_inline_queries_answer_with_a_button():
    from test_callback_inline import inline_envelope

    app, native = _client()
    query = InlineQuery._from_dict(app, inline_envelope()["inline_query"])
    button = InlineQueryResultsButton("Open", web_app=WebAppInfo("https://example.org/app"))
    run(query.answer([], button=button))
    assert native.last("answer_inline_query").args["switch_webview_text"] == "Open"


def test_invoice_results():
    app, native = _client()
    content = InputInvoiceMessageContent(
        "Coffee", "A cup", b"order-1", "XTR", [LabeledPrice("Cup", 5)], need_email=True
    )
    result = InlineQueryResultArticle("Buy", content, id="r1")
    run(app.answer_inline_query("5", [result]))
    (written,) = native.last("answer_inline_query").args["results"]
    assert written["send_message"] == {
        "kind": "invoice",
        "title": "Coffee",
        "description": "A cup",
        "payload": "order-1",
        "currency": "XTR",
        "prices": [{"label": "Cup", "amount": 5}],
        "need_email": True,
        "reply_markup": None,
    }
