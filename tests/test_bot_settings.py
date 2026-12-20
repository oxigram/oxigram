"""The bot's settings past Pyrogram 2.0.106 (Bot API 10.5's setMySettings),
and what reads them back on the bot's own user."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.types import User
from test_message_effects import run


def _client(replies=None):
    app = oxigram.Client("t_bot_settings", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies or {})
    object.__setattr__(app, "_client", native)
    return app, native


def test_set_my_settings_sends_only_the_settings_given():
    app, native = _client({"set_bot_settings": True})
    assert (
        run(
            app.set_my_settings(
                supports_inline_queries=True,
                inline_query_placeholder="",
                can_join_groups=False,
                has_topic_sidebar=True,
                callback_query_mode="inline",
                inline_feedback_share_denominator=0,
            )
        )
        is True
    )
    assert native.last("set_bot_settings").args == {
        "settings": {
            "supports_inline_queries": True,
            "inline_query_placeholder": "",
            "can_join_groups": False,
            "has_topic_sidebar": True,
            "callback_query_mode": "inline",
            "inline_feedback_share_denominator": 0,
        }
    }
    run(app.set_my_settings())
    assert native.last("set_bot_settings").args == {"settings": {}}


def test_set_my_settings_rejects_unknown_modes():
    app, native = _client({"set_bot_settings": True})
    with pytest.raises(ValueError):
        run(app.set_my_settings(callback_query_mode="message"))
    with pytest.raises(ValueError):
        run(app.set_my_settings(inline_feedback_share_denominator=5))
    assert native.calls == []


def test_set_my_settings_is_keyword_only():
    app, _ = _client()
    with pytest.raises(TypeError):
        run(app.set_my_settings(True))  # type: ignore[misc]


def test_get_me_reads_the_settings_back():
    app, _ = _client(
        {
            "get_me": {
                "v": 1,
                "id": 7,
                "is_self": True,
                "is_bot": True,
                "first_name": "Bot",
                "supports_inline_queries": True,
                "inline_query_placeholder": "Search…",
                "needs_inline_query_location": True,
                "has_topic_sidebar": False,
                "active_usernames": ["the_bot", "the_bot_ai"],
            }
        }
    )
    me = run(app.get_me())
    assert isinstance(me, User)
    assert me.inline_query_placeholder == "Search…"
    assert me.needs_inline_query_location is True
    assert me.has_topic_sidebar is False
    assert me.active_usernames == ["the_bot", "the_bot_ai"]
    user = User._from_dict({"v": 1, "id": 8, "first_name": "U"})
    assert user is not None
    assert user.inline_query_placeholder is None and user.has_topic_sidebar is None
