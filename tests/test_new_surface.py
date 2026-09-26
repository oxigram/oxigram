"""The new client surface: keyboards, users, message serialization."""

from __future__ import annotations

import json

import pytest
from conftest import envelope
from oxigram import Client
from oxigram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    User,
)


def make_client(**kwargs):
    return Client("t_surface", api_id=1, api_hash="h", workers=1, **kwargs)


# -- inline keyboards ------------------------------------------------------------


def test_inline_markup_serializes_for_the_native_core():
    markup = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton("A", callback_data="a"),
                InlineKeyboardButton("B", url="https://x"),
            ],
            [InlineKeyboardButton("C", callback_data="c")],
        ]
    )
    rows = json.loads(markup._to_native_json())
    assert rows == [
        [{"text": "A", "callback_data": "a"}, {"text": "B", "url": "https://x"}],
        [{"text": "C", "callback_data": "c"}],
    ]


def test_reply_markup_rejects_unknown_types():
    app = make_client()
    with pytest.raises(TypeError, match="unsupported reply_markup"):
        app._reply_markup_json(object())


# -- users ------------------------------------------------------------------------


def test_user_mention_and_language_code():
    user = User(id=42, first_name="Bob")
    assert user.mention == '<a href="tg://user?id=42">Bob</a>'
    assert User(id=1, language_code="pt-BR").language_code == "pt-BR"


def test_user_dc_id_defaults_to_none_and_is_json_roundtrippable():
    assert User(id=1).dc_id is None
    user = User(id=1, dc_id=4)
    assert user.dc_id == 4
    assert user.json()["dc_id"] == 4
    assert User(id=1, dc_id=None).json() == {
        "id": 1,
        "is_bot": None,
        "first_name": None,
        "last_name": None,
        "username": None,
        "language_code": None,
    }


def test_user_dc_id_flows_from_the_envelope():
    update = envelope("hi")
    update["message"]["from_user"]["dc_id"] = 5
    message = Message._from_dict(None, update["message"])
    assert message.from_user.dc_id == 5


# -- message serialization -----------------------------------------------------------


def test_message_json_is_str_json():
    message = Message._from_dict(None, envelope("hello world", message_id=7)["message"])
    data = message.json()
    assert data["message_id"] == 7
    assert data["text"] == "hello world"
    assert data["chat"]["id"] == 111
    assert json.loads(str(message))["message_id"] == 7
