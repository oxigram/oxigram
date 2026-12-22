from __future__ import annotations

import asyncio
import inspect

import pytest
from oxigram import Client, filters
from oxigram.types import Message, User

pytestmark = pytest.mark.filterwarnings("ignore")


def make_client(workers=1):
    """A client that never touches the native layer (no start())."""
    app = Client("filters_test", api_id=1, api_hash="h", workers=workers)
    app.me = User(
        id=999001, is_bot=True, first_name="Oxigram", last_name=None, username="oxigram_test_bot"
    )
    return app


def make_message(
    text,
    chat_type="private",
    sender_id=222,
    sender_bot=False,
    sender_username=None,
    reply_to=None,
    outgoing=False,
    caption=None,
    media=False,
    photo=None,
):
    m = Message._from_dict(
        None,
        {
            "id": 1,
            "text": text,
            "caption": caption,
            "date": 0,
            "outgoing": outgoing,
            "service": None,
            "chat": {
                "v": 1,
                "id": 111 if chat_type in ("private", "bot") else -1001234,
                "type": chat_type,
                "title": "Group" if chat_type not in ("private", "bot") else None,
                "username": "test_chat",
                "first_name": "Alice" if chat_type in ("private", "bot") else None,
                "last_name": None,
            },
            "from_user": {
                "v": 1,
                "id": sender_id,
                "is_bot": sender_bot,
                "is_self": False,
                "first_name": "Alice",
                "last_name": None,
                "username": sender_username,
            },
            "sender_chat": None,
            "reply_to_message_id": reply_to,
            "media": media,
            "photo": photo,
        },
    )
    return m


def matches(app, flt, message):
    return asyncio.run(flt(app, message))


# -- basic filters ------------------------------------------------------------


def test_basic_filters():
    app = make_client()
    assert matches(app, filters.all, make_message("hi"))
    assert matches(app, filters.text, make_message("hi"))
    assert not matches(app, filters.text, make_message(None, caption="cap", media=True))
    assert matches(app, filters.caption, make_message(None, caption="cap", media=True))
    assert matches(app, filters.incoming, make_message("x"))
    assert matches(app, filters.outgoing, make_message("x", outgoing=True))
    assert not matches(app, filters.outgoing, make_message("x"))
    assert matches(app, filters.bot, make_message("x", sender_bot=True))
    assert matches(app, filters.reply, make_message("x", reply_to=5))
    assert matches(app, filters.media, make_message(None, media=True))
    assert not matches(app, filters.media, make_message("x"))
    assert not matches(app, filters.photo, make_message("x"))  # absent field


def test_photo_filter_matches_photo_messages():
    app = make_client()
    photo = {"v": 1, "file_id": "AgAD...", "width": 8, "height": 8, "file_size": 8}
    m = make_message(None, caption="cap", media="photo", photo=photo)
    assert matches(app, filters.photo, m)
    assert matches(app, filters.media, m)
    assert matches(app, filters.caption, m)
    assert not matches(app, filters.text, m)


def test_chat_type_filters():
    app = make_client()
    assert matches(app, filters.private, make_message("x", "private"))
    assert matches(app, filters.private, make_message("x", "bot"))
    assert not matches(app, filters.private, make_message("x", "group"))
    assert matches(app, filters.group, make_message("x", "group"))
    assert matches(app, filters.group, make_message("x", "supergroup"))
    assert not matches(app, filters.group, make_message("x", "channel"))
    assert matches(app, filters.channel, make_message("x", "channel"))


def test_combinators():
    app = make_client()
    m = make_message("x", "private")
    assert matches(app, filters.text & filters.private, m)
    assert not matches(app, filters.text & filters.group, m)
    assert matches(app, filters.text | filters.group, m)
    assert matches(app, ~filters.group, m)
    assert not matches(app, ~filters.private, m)


def test_short_circuit_evaluated_once():
    app = make_client()
    calls = []

    async def spy(flt, client, update):
        calls.append("spy")
        return False

    flt = filters.create(spy)
    m = make_message("x")
    # False & anything -> right side skipped
    asyncio.run((flt & filters.all)(app, m))
    assert calls == ["spy"]


# -- command filter -----------------------------------------------------------


def test_command_basic():
    app = make_client()
    m = make_message("/start")
    assert matches(app, filters.command("start"), m)
    assert m.command == ["start"]

    m2 = make_message("/start now")
    assert matches(app, filters.command("start"), m2)
    assert m2.command == ["start", "now"]

    m3 = make_message("/help")
    assert not matches(app, filters.command("start"), m3)
    assert m3.command is None


def test_command_with_args_and_quotes():
    app = make_client()
    m = make_message('/save key "some value here"')
    assert matches(app, filters.command("save"), m)
    assert m.command == ["save", "key", "some value here"]


def test_command_with_bot_username_suffix():
    app = make_client()
    m = make_message("/start@oxigram_test_bot hello")
    assert matches(app, filters.command("start"), m)
    assert m.command == ["start", "hello"]

    m2 = make_message("/start@other_bot hello")
    assert not matches(app, filters.command("start"), m2)


def test_command_case_insensitive_and_prefixes():
    app = make_client()
    assert matches(app, filters.command("start"), make_message("/START"))
    assert not matches(app, filters.command("Start", case_sensitive=True), make_message("/start"))
    assert matches(app, filters.command("start", prefixes=["!", "."]), make_message("!start"))
    assert matches(app, filters.command("start", prefixes=None), make_message("start"))


def test_command_multiple_and_caption():
    app = make_client()
    assert matches(app, filters.command(["start", "help"]), make_message("/help"))
    m = make_message(None, caption="/start", media=True)
    assert matches(app, filters.command("start"), m)


def test_command_reset_on_non_match():
    app = make_client()
    m = make_message("/start")
    assert matches(app, filters.command("start"), m)
    m.command = ["stale"]
    assert not matches(app, filters.command("help"), m)
    assert m.command is None


# -- regex / user / chat filters -------------------------------------------------


def test_regex_filter_sets_matches():
    app = make_client()
    m = make_message("issue 123 and issue 456")
    flt = filters.regex(r"issue (\d+)")
    assert matches(app, flt, m)
    assert [x.group(1) for x in m.matches] == ["123", "456"]

    m2 = make_message("nothing here")
    assert not matches(app, flt, m2)
    assert m2.matches is None


def test_user_filter():
    app = make_client()
    assert matches(app, filters.user(222), make_message("x"))
    assert not matches(app, filters.user(999), make_message("x"))
    assert matches(app, filters.user("alice"), make_message("x", sender_username="alice"))
    assert matches(app, filters.user(["alice", 999]), make_message("x", sender_username="alice"))
    assert not matches(app, filters.user("@alice"), make_message("x", sender_username=None))


def test_chat_filter():
    app = make_client()
    assert matches(app, filters.chat(111), make_message("x"))
    assert not matches(app, filters.chat(-1), make_message("x"))
    assert matches(app, filters.chat("test_chat"), make_message("x"))
    assert matches(app, filters.chat(["test_chat", 5]), make_message("x"))


@pytest.mark.parametrize("set_filter", [filters.user, filters.chat])
def test_set_filters_combine_as_filters_not_sets(set_filter):
    app = make_client()
    a, b = set_filter(1), set_filter(2)
    for combined in (a & b, a | b, ~a, a & filters.text, filters.text | a):
        assert isinstance(combined, filters.Filter)
        assert not isinstance(combined, set)
    assert matches(app, ~set_filter(-1) & filters.text, make_message("x"))
    assert not matches(app, set_filter(-1) | ~filters.text, make_message("x"))


def test_custom_filter():
    app = make_client()

    async def only_hi(flt, client, message):
        return message.text == "hi"

    assert matches(app, filters.create(only_hi), make_message("hi"))
    assert not matches(app, filters.create(only_hi), make_message("hey"))


def test_keyboard_filters_tell_the_markups_apart():
    from oxigram.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

    app = make_client()
    plain = make_message("x")
    inline = make_message("x")
    inline.reply_markup = InlineKeyboardMarkup([[InlineKeyboardButton("a", callback_data="a")]])
    reply = make_message("x")
    reply.reply_markup = ReplyKeyboardMarkup([["a"]])
    assert matches(app, filters.inline_keyboard, inline)
    assert not matches(app, filters.inline_keyboard, reply)
    assert not matches(app, filters.inline_keyboard, plain)
    assert matches(app, filters.reply_keyboard, reply)
    assert not matches(app, filters.reply_keyboard, inline)


def test_filters_are_told_apart_by_how_their_type_is_called():
    from oxigram._callables import _has_async_call, is_async_callable

    class Sync:
        def __call__(self, client, update):
            return True

    class Async:
        async def __call__(self, client, update):
            return True

    async def function(client, update):
        return True

    assert not is_async_callable(Sync())
    assert is_async_callable(Async())
    assert is_async_callable(filters.private & filters.text)
    assert is_async_callable(
        filters.create(lambda _, __, ___: True)
    ) is inspect.iscoroutinefunction(filters.create(lambda _, __, ___: True).__call__)
    # as before the answer was remembered: a function's own type is not async
    assert not is_async_callable(function)

    # a bot that makes filters as it runs doesn't keep them all alive
    for _ in range(2000):
        is_async_callable(filters.create(lambda _, __, ___: True))
    assert _has_async_call.cache_info().currsize <= 1024
