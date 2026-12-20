"""Keyboard features past Pyrogram 2.0.106: button styles and icons, disabled
buttons, force-reply keyboards and managed-bot request buttons."""

from __future__ import annotations

import oxigram
import pyrogram
import pytest
from conftest import envelope
from oxigram.types import (
    DisabledButton,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    KeyboardButtonRequestManagedBot,
    Message,
    ReplyKeyboardMarkup,
)
from oxigram.types.reply_keyboard import reply_markup_from_dict


def test_received_inline_styles_and_disabled_buttons():
    markup = reply_markup_from_dict(
        {
            "type": "inline",
            "force_reply": True,
            "inline_keyboard": [
                [
                    {
                        "text": "delete",
                        "callback_data": "del",
                        "style": "danger",
                        "icon_custom_emoji_id": "5368324170671202286",
                    },
                    {"text": "soon", "disabled": True},
                ]
            ],
        }
    )
    assert isinstance(markup, InlineKeyboardMarkup)
    assert markup.force_reply is True
    styled, disabled = markup.inline_keyboard[0]
    assert (styled.style, styled.icon_custom_emoji_id) == ("danger", "5368324170671202286")
    assert styled.disabled is None
    assert isinstance(disabled.disabled, DisabledButton)
    assert disabled.style is None
    # a received keyboard sends back as it came
    assert markup._to_native() == {
        "type": "inline",
        "force_reply": True,
        "rows": [
            [
                {
                    "text": "delete",
                    "callback_data": "del",
                    "style": "danger",
                    "icon_custom_emoji_id": "5368324170671202286",
                },
                {"text": "soon", "disabled": True},
            ]
        ],
    }


def test_received_reply_keyboard_with_managed_bot_request():
    markup = reply_markup_from_dict(
        {
            "type": "reply",
            "force_reply": True,
            "keyboard": [
                [
                    {
                        "text": "new bot",
                        "style": "success",
                        "request_managed_bot": {
                            "request_id": 8,
                            "suggested_name": "Helper",
                            "suggested_username": None,
                        },
                    }
                ]
            ],
        }
    )
    assert isinstance(markup, ReplyKeyboardMarkup)
    assert markup.force_reply is True
    (button,) = markup.keyboard[0]
    assert isinstance(button, KeyboardButton)
    assert button.style == "success"
    request = button.request_managed_bot
    assert isinstance(request, KeyboardButtonRequestManagedBot)
    assert (request.request_id, request.suggested_name) == (8, "Helper")
    native = markup._to_native()
    assert native["force_reply"] is True
    assert native["rows"][0][0] == {
        "text": "new bot",
        "style": "success",
        "request_managed_bot": {
            "request_id": 8,
            "suggested_name": "Helper",
            "suggested_username": None,
        },
    }


def test_sent_buttons_carry_style_and_icon():
    button = InlineKeyboardButton(
        "go", callback_data="go", style="primary", icon_custom_emoji_id="123"
    )
    assert button._to_native() == {
        "text": "go",
        "callback_data": "go",
        "style": "primary",
        "icon_custom_emoji_id": "123",
    }
    assert InlineKeyboardButton("off", disabled=DisabledButton())._to_native() == {
        "text": "off",
        "disabled": True,
    }
    # an action wins over `disabled`, as over every later field
    assert (
        "disabled"
        not in InlineKeyboardButton("x", callback_data="x", disabled=DisabledButton())._to_native()
    )
    with pytest.raises(ValueError):
        InlineKeyboardButton("idle", style="danger")._to_native()
    assert KeyboardButton("hi", icon_custom_emoji_id="5")._to_native() == {
        "text": "hi",
        "icon_custom_emoji_id": "5",
    }


def test_pyrogram_buttons_serialize_as_before():
    assert InlineKeyboardButton("a", callback_data="a")._to_native() == {
        "text": "a",
        "callback_data": "a",
    }
    assert KeyboardButton("b", request_contact=True)._to_native() == {
        "text": "b",
        "request_contact": True,
    }
    assert InlineKeyboardMarkup([[InlineKeyboardButton("a", url="https://x")]])._to_native() == {
        "type": "inline",
        "rows": [[{"text": "a", "url": "https://x"}]],
    }


@pytest.mark.parametrize("cls", [oxigram.Client, pyrogram.Client])
def test_messages_carry_styled_keyboards(cls):
    app = cls("t_button_styles", api_id=1, api_hash="h", workers=1)
    data = envelope("pick")["message"]
    data["reply_markup"] = {
        "type": "inline",
        "force_reply": False,
        "inline_keyboard": [[{"text": "a", "callback_data": "a", "style": "primary"}]],
    }
    msg = Message._from_dict(app, data)
    (button,) = msg.reply_markup.inline_keyboard[0]
    assert button.callback_data == "a"
    assert button.style == "primary"
