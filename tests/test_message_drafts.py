"""Streaming message drafts past Pyrogram 2.0.106: ``Client.send_message_draft``."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.types import MessageEntity
from test_message_effects import run


def _client():
    app = oxigram.Client("t_message_drafts", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=True)
    object.__setattr__(app, "_client", native)
    return app, native


def test_send_message_draft_parses_text_and_passes_flags():
    app, native = _client()
    assert run(
        app.send_message_draft(
            42, 7, "**Thinking** hard", message_thread_id=3, can_stop=True, keep_on_stop=True
        )
    )
    assert native.last("send_message_draft").args == {
        "chat_id": 42,
        "draft_id": 7,
        "text": "Thinking hard",
        "entities": [{"type": "bold", "offset": 0, "length": 8}],
        "message_thread_id": 3,
        "can_stop": True,
        "keep_on_stop": True,
    }


def test_send_message_draft_plain_and_empty():
    app, native = _client()
    run(app.send_message_draft(42, 1))
    call = native.last("send_message_draft")
    assert (call["text"], call["entities"], call["can_stop"], call["keep_on_stop"]) == (
        "",
        None,
        False,
        False,
    )
    entity = MessageEntity(type=oxigram.enums.MessageEntityType.ITALIC, offset=0, length=2)
    run(app.send_message_draft(42, 2, "*a*", entities=[entity]))
    assert native.last("send_message_draft")["text"] == "*a*"


def test_send_message_draft_refuses_a_zero_id():
    app, _ = _client()
    with pytest.raises(ValueError, match="non-zero"):
        run(app.send_message_draft(42, 0, "x"))
