"""The new client surface: keyboards, admins, members, users."""

from __future__ import annotations

import asyncio
import json

import oxigram._fakenative as fakenative
import pytest
from conftest import DEFAULT_SCRIPT, envelope, set_script
from oxigram import Client
from oxigram.types import (
    ChatPermissions,
    ChatPrivileges,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    User,
)


@pytest.fixture(autouse=True)
def isolated_script(tmp_path):
    set_script([], path=tmp_path / "script.jsonl")
    yield
    set_script([], path=DEFAULT_SCRIPT)


def make_client(tmp_path, **kwargs):
    return Client(
        "t_admin",
        api_id=1,
        api_hash="h",
        bot_token="1:fake",
        workdir=str(tmp_path),
        workers=1,
        **kwargs,
    )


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


def test_send_message_carries_reply_markup(tmp_path):
    app = make_client(tmp_path)

    async def main():
        await app.start()
        markup = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton("Hi", callback_data="hi")]]
        )
        await app.send_message(123, "text", reply_markup=markup)
        await app.stop()

    asyncio.run(main())

    sends = [r for r in fakenative.SENT if r["method"] == "send_message"]
    assert sends[-1]["reply_markup"] == [[{"text": "Hi", "callback_data": "hi"}]]


def test_message_reply_text_forwards_markup(tmp_path):
    app = make_client(tmp_path)

    async def main():
        await app.start()
        message = Message._from_dict(app, envelope("hello", chat_id=321)["message"])
        markup = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton("Go", callback_data="go")]]
        )
        await message.reply_text("hey", reply_markup=markup)
        await app.stop()

    asyncio.run(main())
    sends = [r for r in fakenative.SENT if r["method"] == "send_message"]
    assert sends[0]["reply_markup"] == [[{"text": "Go", "callback_data": "go"}]]


def test_reply_markup_rejects_unknown_types(tmp_path):
    app = make_client(tmp_path)
    with pytest.raises(TypeError, match="unsupported reply_markup"):
        app._reply_markup_json(object())


# -- users ------------------------------------------------------------------------


def test_get_users(tmp_path):
    app = make_client(tmp_path)

    async def main():
        await app.start()
        users = await app.get_users([1, 2])
        single = await app.get_users(3)
        await app.stop()
        return users, single

    users, single = asyncio.run(main())
    assert [u.id for u in users] == [1, 2]
    assert all(isinstance(u, User) for u in users)
    assert isinstance(single, User)
    assert single.id == 3


def test_user_mention_and_language_code():
    user = User(id=42, first_name="Bob")
    assert user.mention == '<a href="tg://user?id=42">Bob</a>'
    assert User(id=1, language_code="pt-BR").language_code == "pt-BR"


# -- user dc_id ---------------------------------------------------------------------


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


def test_me_and_get_users_carry_dc_id(tmp_path):
    app = make_client(tmp_path)

    async def main():
        await app.start()
        me = await app.get_me()
        users = await app.get_users([1, 2])
        await app.stop()
        return me, users

    me, users = asyncio.run(main())
    assert me.dc_id == 2
    assert all(user.dc_id == 2 for user in users)


# -- chat administration ------------------------------------------------------------


def test_member_and_bound_chat_methods(tmp_path):
    app = make_client(tmp_path)

    async def main():
        await app.start()
        member = await app.get_chat_member(-100500, 222)
        assert member.status is not None
        assert member.user.id == 222
        assert member.privileges is not None and member.privileges.can_restrict_members

        # the bound Chat methods route to the same native calls
        raw = envelope("x", chat_id=-100500, chat_type="supergroup")
        message = Message._from_dict(app, raw["message"])
        assert message.chat is not None
        bound = await message.chat.get_member(222)
        assert bound.user.id == 222
        assert await message.chat.get_members_count() == 42
        members = [m.user.id async for m in message.chat.get_members(filter="administrators")]
        assert members == [1, 2]

        await app.ban_chat_member(-100500, 222, until_date=1000)
        await app.unban_chat_member(-100500, 222)
        await app.restrict_chat_member(-100500, 222, ChatPermissions(can_send_messages=True))
        await app.promote_chat_member(-100500, 222, ChatPrivileges(can_pin_messages=True))
        await app.pin_chat_message(-100500, 99)
        await app.unpin_chat_message(-100500, 99)
        await app.unpin_all_chat_messages(-100500)
        await app.stop()

    asyncio.run(main())

    methods = [r["method"] for r in fakenative.SENT]
    for expected in (
        "get_chat_member",
        "get_chat_members_count",
        "get_chat_members",
        "ban_chat_member",
        "unban_chat_member",
        "restrict_chat_member",
        "promote_chat_member",
        "pin_chat_message",
        "unpin_chat_message",
        "unpin_all_chat_messages",
    ):
        assert expected in methods, f"missing {expected}"

    bans = next(r for r in fakenative.SENT if r["method"] == "ban_chat_member")
    assert bans["until_date"] == 1000
    restricts = next(r for r in fakenative.SENT if r["method"] == "restrict_chat_member")
    assert restricts["permissions"]["can_send_messages"] is True
    promotes = next(r for r in fakenative.SENT if r["method"] == "promote_chat_member")
    assert promotes["privileges"]["can_pin_messages"] is True
    members = next(r for r in fakenative.SENT if r["method"] == "get_chat_members")
    assert members["filter"] == "administrators"


# -- message serialization -----------------------------------------------------------


def test_message_json_is_str_json():
    message = Message._from_dict(None, envelope("hello world", message_id=7)["message"])
    data = message.json()
    assert data["message_id"] == 7
    assert data["text"] == "hello world"
    assert data["chat"]["id"] == 111
    assert json.loads(str(message))["message_id"] == 7
