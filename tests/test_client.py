"""Full-stack tests through the fake native: start, dispatch, reply, stop."""

from __future__ import annotations

import asyncio

import oxigram._fakenative as fakenative
import pytest
from conftest import DEFAULT_SCRIPT, envelope, set_script
from oxigram import Client, filters
from oxigram.handlers import EditedMessageHandler
from oxigram.types import Message


@pytest.fixture(autouse=True)
def isolated_script(tmp_path):
    set_script([], path=tmp_path / "script.jsonl")
    yield
    set_script([], path=DEFAULT_SCRIPT)


def run_bot(app, script, tmp_path):
    """Start the app, feed `script` envelopes, wait until drained, stop."""
    set_script(script, path=tmp_path / "script.jsonl")
    asyncio.run(app._run_drained())


def test_start_signs_in_and_gets_me(tmp_path):
    app = Client(
        "t_start", api_id=1, api_hash="h", bot_token="1:fake", workdir=str(tmp_path), workers=1
    )
    run_bot(app, [], tmp_path)

    assert app.is_started is False  # stopped at the end
    methods = [r["method"] for r in fakenative.SENT]
    assert "sign_in_bot" in methods
    assert "start_updates" in methods
    assert "stop" in methods


def test_handler_receives_message_and_replies(tmp_path):
    app = Client(
        "t_reply", api_id=1, api_hash="h", bot_token="1:fake", workdir=str(tmp_path), workers=1
    )
    got = []

    @app.on_message(filters.command("start"))
    async def start_handler(client, message):
        got.append(message)
        await message.reply_text(f"Welcome, {message.from_user.first_name}!")

    @app.on_message(filters.text & ~filters.command("start"))
    async def echo(client, message):
        await message.reply(message.text, quote=False)

    run_bot(
        app,
        [
            envelope("/start"),
            envelope("hello world"),
        ],
        tmp_path,
    )

    assert got and got[0].text == "/start"
    assert got[0].command == ["start"]
    assert got[0].from_user.first_name == "Alice"

    sends = [r for r in fakenative.SENT if r["method"] == "send_message"]
    assert len(sends) == 2
    assert sends[0]["text"] == "Welcome, Alice!"
    assert sends[0]["chat_id"] == 111
    assert sends[0]["reply_to_message_id"] is None  # private chat: no quote
    assert sends[1]["text"] == "hello world"
    assert sends[1]["reply_to_message_id"] is None


def test_quote_default_in_groups(tmp_path):
    app = Client(
        "t_quote", api_id=1, api_hash="h", bot_token="1:fake", workdir=str(tmp_path), workers=1
    )

    @app.on_message(filters.text)
    async def echo(client, message):
        await message.reply(message.text)

    run_bot(
        app,
        [
            envelope("hi from the group", chat_id=-1001234567890, chat_type="supergroup"),
        ],
        tmp_path,
    )

    sends = [r for r in fakenative.SENT if r["method"] == "send_message"]
    assert sends[-1]["chat_id"] == -1001234567890
    assert sends[-1]["reply_to_message_id"] == 1  # group: quote by default


def test_edited_update_and_unknown_envelopes(tmp_path):
    app = Client(
        "t_edited", api_id=1, api_hash="h", bot_token="1:fake", workdir=str(tmp_path), workers=1
    )
    seen = []

    @app.on_message(filters.all)
    async def new_h(client, message):
        seen.append(("new", message.text))

    async def edited_h(client: Client, message: Message):
        seen.append(("edited", message.text))

    app.add_handler(EditedMessageHandler(edited_h), 0)

    run_bot(
        app,
        [
            envelope("v1"),
            envelope("v2", update_type="edited_message"),
            {"v": 1, "type": "raw", "name": "user_status"},
        ],
        tmp_path,
    )

    assert seen == [("new", "v1"), ("edited", "v2")]


def test_run_offline_with_fake_credentials(tmp_path):
    """A pyrogram-style bot with no api_id runs offline thanks to fake mode."""
    app = Client("t_nocreds", workdir=str(tmp_path), workers=1)

    @app.on_message(filters.text)
    async def h(client, message):
        await message.reply("ok")

    run_bot(app, [envelope("ping")], tmp_path)
    sends = [r for r in fakenative.SENT if r["method"] == "send_message"]
    assert sends[-1]["text"] == "ok"


def test_send_message_directly(tmp_path):
    async def main():
        app = Client(
            "t_send", api_id=1, api_hash="h", bot_token="1:fake", workdir=str(tmp_path), workers=1
        )
        async with app:
            sent = await app.send_message(111, "direct hello")
            assert sent.id is not None
            assert sent.text == "direct hello"
            assert sent.outgoing is True

            await app.edit_message_text(111, sent.id, "edited hello")
            edits = [r for r in fakenative.SENT if r["method"] == "edit_message_text"]
            assert edits[-1]["text"] == "edited hello"

            # edits return the edited Message, like Pyrogram
            edited = await app.edit_message_text(111, sent.id, "edited again")
            assert isinstance(edited, Message)
            assert edited.id == sent.id
            assert edited.text == "edited again"
            assert edited.outgoing is True

            # the bound method returns it too
            rebound = await sent.edit_text("bound edit")
            assert isinstance(rebound, Message)
            assert rebound.text == "bound edit"
            assert rebound.chat.id == 111

            assert await app.delete_messages(111, [sent.id]) is True
            assert app.me.username == "oxigram_test_bot"
            assert app.username == "oxigram_test_bot"
            assert app.id == 999001

    asyncio.run(main())


def test_send_message_by_username(tmp_path):
    async def main():
        app = Client(
            "t_username",
            api_id=1,
            api_hash="h",
            bot_token="1:fake",
            workdir=str(tmp_path),
            workers=1,
        )
        async with app:
            await app.send_message("@somebot", "hi")
            await app.send_message("me", "note to self")

        sends = [r for r in fakenative.SENT if r["method"] == "send_message"]
        assert sends[-2]["method"] == "send_message"
        assert sends[-1]["chat_id"] == 999001  # "me" resolved to the bot itself

    asyncio.run(main())


def test_parse_mode_mapping(tmp_path):
    async def main():
        app = Client(
            "t_parse", api_id=1, api_hash="h", bot_token="1:fake", workdir=str(tmp_path), workers=1
        )
        async with app:
            await app.send_message(111, "a")
            await app.send_message(111, "b", parse_mode="html")
            await app.send_message(111, "c", parse_mode="disabled")
            from oxigram.enums import ParseMode

            app.set_parse_mode(ParseMode.HTML)
            await app.send_message(111, "d")

        modes = [r["parse_mode"] for r in fakenative.SENT if r["method"] == "send_message"]
        assert modes == ["markdown", "html", "none", "html"]

    asyncio.run(main())


def test_start_twice_raises(tmp_path):
    async def main():
        app = Client(
            "t_twice", api_id=1, api_hash="h", bot_token="1:fake", workdir=str(tmp_path), workers=1
        )
        async with app:
            with pytest.raises(ConnectionError):
                await app.start()

    asyncio.run(main())


def test_missing_credentials_when_not_fake(tmp_path, monkeypatch):
    monkeypatch.setenv("OXIGRAM_FAKE_NATIVE", "")
    import oxigram.bridge as bridge

    bridge.reset()

    app = Client("t_nocreds_real", api_id=None, api_hash=None, workdir=str(tmp_path), workers=1)

    async def main():
        with pytest.raises(ValueError):
            await app.start()

    asyncio.run(main())
