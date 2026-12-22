"""Inline and reply keyboards, `User` fields and `Message.json()`."""

from __future__ import annotations

import asyncio
import json

import pyrogram
import pytest
from conftest import envelope
from oxigram import Client
from oxigram.enums import ParseMode
from oxigram.parser import Parser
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
    assert markup._to_native() == {
        "type": "inline",
        "rows": [
            [{"text": "A", "callback_data": "a"}, {"text": "B", "url": "https://x"}],
            [{"text": "C", "callback_data": "c"}],
        ],
    }


def test_every_inline_button_kind_serializes():
    from oxigram.types import CallbackGame, WebAppInfo

    buttons = [
        InlineKeyboardButton("bytes", callback_data=b"\xff\x00"),
        InlineKeyboardButton("share", switch_inline_query="q"),
        InlineKeyboardButton("here", switch_inline_query_current_chat="q"),
        InlineKeyboardButton("play", callback_game=CallbackGame()),
        InlineKeyboardButton("app", web_app=WebAppInfo("https://app")),
    ]
    native = InlineKeyboardMarkup([buttons])._to_native()["rows"][0]
    assert native == [
        {"text": "bytes", "callback_data_b64": "_wA"},
        {"text": "share", "switch_inline_query": "q"},
        {"text": "here", "switch_inline_query_current_chat": "q"},
        {"text": "play", "callback_game": True},
        {"text": "app", "web_app_url": "https://app"},
    ]
    # and each parses back from the schema the core echoes
    back = [InlineKeyboardButton._from_dict(button) for button in native]
    assert back[0].callback_data == b"\xff\x00"
    assert back[1].switch_inline_query == "q"
    assert back[3].callback_game is not None
    assert back[4].web_app.url == "https://app"


def test_a_button_without_an_action_is_an_error():
    with pytest.raises(ValueError, match="does nothing"):
        InlineKeyboardMarkup([[InlineKeyboardButton("idle")]])._to_native()


def test_user_buttons_carry_the_resolved_access_hash():
    from oxigram import raw

    app = make_client()

    async def resolve_peer(peer_id):
        return raw.types.InputPeerUser(user_id=peer_id, access_hash=77)

    app.resolve_peer = resolve_peer
    markup = InlineKeyboardMarkup([[InlineKeyboardButton("me", user_id=42)]])
    native = asyncio.run(app._reply_markup(markup))
    assert native["rows"] == [[{"text": "me", "user_id": 42, "access_hash": 77}]]


def test_login_url_buttons_name_their_bot():
    from oxigram import raw
    from oxigram.types import LoginUrl

    app = make_client()

    async def resolve_peer(peer_id):
        assert peer_id == "@loginbot"
        return raw.types.InputPeerUser(user_id=9, access_hash=3)

    app.resolve_peer = resolve_peer
    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("self", login_url=LoginUrl("https://l")),
                InlineKeyboardButton(
                    "other",
                    login_url=LoginUrl(
                        "https://l",
                        forward_text="fw",
                        bot_username="@loginbot",
                        request_write_access=True,
                    ),
                ),
            ]
        ]
    )
    native = asyncio.run(app._reply_markup(markup))
    assert native["rows"] == [
        [
            # no bot: the core logs in with the account itself
            {"text": "self", "login_url": {"url": "https://l"}},
            {
                "text": "other",
                "login_url": {
                    "url": "https://l",
                    "forward_text": "fw",
                    "request_write_access": True,
                    "bot_id": 9,
                    "bot_access_hash": 3,
                },
            },
        ]
    ]


def test_received_login_url_buttons_parse():
    button = InlineKeyboardButton._from_dict(
        {"text": "log in", "login_url": {"url": "https://l", "forward_text": "fw", "button_id": 7}}
    )
    assert button.url is None
    assert (button.login_url.url, button.login_url.forward_text) == ("https://l", "fw")
    assert button.login_url.button_id == 7


def test_reply_keyboards_serialize_and_parse_back():
    from oxigram.types import ForceReply, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
    from oxigram.types.reply_keyboard import reply_markup_from_dict

    keyboard = ReplyKeyboardMarkup(
        [["Yes", KeyboardButton("Share", request_contact=True)]],
        resize_keyboard=True,
        placeholder="pick",
    )
    assert keyboard._to_native() == {
        "type": "reply",
        "rows": [[{"text": "Yes"}, {"text": "Share", "request_contact": True}]],
        "persistent": False,
        "resize": True,
        "single_use": False,
        "selective": False,
        "placeholder": "pick",
    }
    assert ReplyKeyboardRemove(selective=True)._to_native() == {
        "type": "remove",
        "selective": True,
    }
    assert ForceReply(placeholder="say")._to_native()["type"] == "force_reply"

    parsed = reply_markup_from_dict(
        {
            "type": "reply",
            "keyboard": [[{"text": "Share", "request_contact": True}]],
            "resize_keyboard": True,
        }
    )
    assert isinstance(parsed, ReplyKeyboardMarkup)
    assert parsed.keyboard[0][0].request_contact is True
    assert parsed.resize_keyboard is True


def test_reply_markup_rejects_unknown_types():
    app = make_client()
    with pytest.raises(TypeError, match="unsupported reply_markup"):
        asyncio.run(app._reply_markup(object()))  # type: ignore[arg-type]


# -- users ------------------------------------------------------------------------


def test_user_mention_and_language_code():
    user = User(id=42, first_name="Bob & Co", last_name="Smith")
    # Pyrogram's Link: first name only, escaped, unquoted href
    assert user.mention == "<a href=tg://user?id=42>Bob &amp; Co</a>"
    assert user.mention("you") == "<a href=tg://user?id=42>you</a>"
    assert user.mention(style=ParseMode.MARKDOWN) == "[Bob &amp; Co](tg://user?id=42)"
    assert User(id=7).mention == "<a href=tg://user?id=7>Deleted Account</a>"
    assert User(id=1, language_code="pt-BR").language_code == "pt-BR"


def test_user_mention_follows_the_client_parse_mode():
    app = make_client()
    app.parse_mode = ParseMode.MARKDOWN
    user = User(id=42, first_name="Bob")
    user._client = app
    assert user.mention == "[Bob](tg://user?id=42)"
    assert user.mention(style=ParseMode.HTML) == "<a href=tg://user?id=42>Bob</a>"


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
    dumped = json.loads(str(message))
    assert (dumped["_"], dumped["id"]) == ("Message", 7)
    assert dumped["chat"]["_"] == "Chat"


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_shims_receive_plain_reply_buttons_as_text(shim):
    """Pyrogram 2.0.106 gave a received plain reply button as its text."""
    import importlib

    import oxigram
    from oxigram.types import KeyboardButton, Message

    data = {
        "id": 1,
        "date": 0,
        "chat": {"id": 5, "type": "private"},
        "reply_markup": {
            "type": "reply",
            "keyboard": [[{"text": "Yes"}, {"text": "Share", "request_contact": True}]],
        },
    }
    legacy = importlib.import_module(shim).Client("t_keyboard", api_id=1, api_hash="h")
    row = Message._from_dict(legacy, data).reply_markup.keyboard[0]
    assert row[0] == "Yes"
    assert isinstance(row[1], KeyboardButton) and row[1].request_contact is True

    app = oxigram.Client("t_keyboard", api_id=1, api_hash="h")
    row = Message._from_dict(app, data).reply_markup.keyboard[0]
    assert isinstance(row[0], KeyboardButton) and row[0].text == "Yes"


@pytest.mark.parametrize("cls", [Client, pyrogram.Client])
@pytest.mark.parametrize(
    ("style", "mode"),
    [
        (ParseMode.HTML, ParseMode.HTML),
        (ParseMode.HTML, ParseMode.DEFAULT),
        (ParseMode.MARKDOWN, ParseMode.DEFAULT),
        (ParseMode.MARKDOWN, ParseMode.MARKDOWN),
    ],
)
@pytest.mark.parametrize(
    "name",
    [
        "Bob [Support](http://evil.tld)",
        "x](http://evil.tld) [",
        "**a** __b__ --c-- ~~d~~ ||e||",
        "***",
        "`a` ```b",
        "[",
        "snake_case - a*b",
    ],
)
def test_a_name_cannot_add_markup_to_its_mention(cls, style, mode, name):
    """A user picks their own name: it must not put links in a bot's message,
    a shim's bot included."""
    app = cls("t_mention", api_id=1, api_hash="h", workers=1)
    mention = User(id=42, first_name=name).mention(style=style)
    parsed = asyncio.run(
        Parser(None, not app._legacy).parse(f"**Hi** {mention}, [ok](http://a.b)", mode)
    )
    if mode == ParseMode.HTML:
        assert parsed["message"] == f"**Hi** {name}, [ok](http://a.b)"
    else:
        assert parsed["message"] == f"Hi {name}, ok"
        assert [e["type"] for e in parsed["entities"]] == ["bold", "text_mention", "text_link"]
        assert parsed["entities"][2]["url"] == "http://a.b"
    (found,) = [e for e in parsed["entities"] if e["type"] == "text_mention"]
    assert (found["user_id"], found["length"]) == (42, len(name))


def test_an_ordinary_name_is_mentioned_as_pyrogram_does():
    mention = User(id=42, first_name="snake_case - a*b (c)").mention
    assert mention == "<a href=tg://user?id=42>snake_case - a*b (c)</a>"
