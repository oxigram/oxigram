"""Link previews past Pyrogram 2.0.106: ``link_preview_options`` on
`send_message` and the text edits, and ``Message.link_preview_options``."""

from __future__ import annotations

import asyncio
import inspect
import json

import oxigram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.types import LinkPreviewOptions, Message

SENT = json.dumps(envelope("ok", message_id=50)["message"])


def run(value):
    """Await a coroutine; outside a loop the call already ran synchronously."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client():
    app = oxigram.Client("t_link_preview", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"edit_inline_message": True}, default=SENT)
    object.__setattr__(app, "_client", native)
    return app, native


def sent(native, method="send_message"):
    call = native.last(method)
    options = json.loads(call["send_options"]) if call["send_options"] else None
    web_page = json.loads(call["web_page_json"]) if call["web_page_json"] else None
    return call["link_preview"], options, web_page


def test_no_options_keep_pyrogram_behavior():
    app, native = _client()
    run(app.send_message(111, "see https://a.example"))
    assert sent(native) == (True, None, None)
    run(app.send_message(111, "see https://a.example", disable_web_page_preview=True))
    assert sent(native) == (False, None, None)


def test_disabled_preview():
    app, native = _client()
    run(app.send_message(111, "x", link_preview_options=LinkPreviewOptions(is_disabled=True)))
    assert sent(native) == (False, None, None)


def test_preview_above_the_text_needs_no_url():
    app, native = _client()
    options = LinkPreviewOptions(show_above_text=True)
    run(app.send_message(111, "see https://a.example", link_preview_options=options))
    assert sent(native) == (True, {"invert_media": True}, None)


def test_a_picked_url_and_size_become_the_preview():
    app, native = _client()
    options = LinkPreviewOptions(url="https://b.example", prefer_large_media=True)
    run(app.send_message(111, "see https://a.example", link_preview_options=options))
    assert sent(native)[2] == {
        "url": "https://b.example",
        "prefer_small_media": False,
        "prefer_large_media": True,
    }


def test_a_size_without_url_applies_to_the_first_link():
    app, native = _client()
    small = LinkPreviewOptions(prefer_small_media=True)
    run(
        app.send_message(111, "a https://a.example b https://b.example", link_preview_options=small)
    )
    assert sent(native)[2]["url"] == "https://a.example"
    # a text link comes before plain links
    run(
        app.send_message(
            111, "[here](https://c.example) https://a.example", link_preview_options=small
        )
    )
    assert sent(native)[2]["url"] == "https://c.example"
    # no link at all: Telegram has nothing to preview
    run(app.send_message(111, "no links", link_preview_options=small))
    assert sent(native)[2] is None


def test_both_preview_arguments_conflict():
    app, _ = _client()
    with pytest.raises(ValueError, match="not both"):
        run(
            app.send_message(
                111,
                "x",
                disable_web_page_preview=True,
                link_preview_options=LinkPreviewOptions(),
            )
        )


def test_text_edits_take_the_options():
    app, native = _client()
    options = LinkPreviewOptions(url="https://b.example", show_above_text=True)
    run(app.edit_message_text(111, 5, "x", link_preview_options=options))
    call = native.last("edit_message_text")
    assert call["invert_media"] is True
    assert json.loads(call["web_page_json"])["url"] == "https://b.example"

    run(app.edit_inline_text("AQAAAA", "x", link_preview_options=options))
    call = native.last("edit_inline_message")
    assert call["invert_media"] is True
    assert json.loads(call["web_page_json"])["url"] == "https://b.example"

    message = Message._from_dict(app, envelope("x", message_id=5)["message"])
    run(message.edit_text("y", link_preview_options=LinkPreviewOptions(is_disabled=True)))
    assert native.last("edit_message_text")["link_preview"] is False
    run(message.reply_text("y", link_preview_options=LinkPreviewOptions(show_above_text=True)))
    assert sent(native)[1] == {"invert_media": True}


def test_received_messages_carry_their_preview_options():
    data = envelope("see https://a.example")["message"]
    data["link_preview_options"] = {
        "is_disabled": False,
        "url": "https://a.example",
        "prefer_small_media": True,
        "prefer_large_media": False,
        "show_above_text": True,
    }
    options = Message._from_dict(None, data).link_preview_options
    assert options is not None
    assert (options.url, options.prefer_small_media, options.show_above_text) == (
        "https://a.example",
        True,
        True,
    )
    assert Message._from_dict(None, envelope("x")["message"]).link_preview_options is None
