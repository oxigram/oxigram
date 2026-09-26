"""Live tests against Telegram's own servers.

The module is skipped unless credentials are provided:

    export TELEGRAM_API_ID=...      # from https://my.telegram.org
    export TELEGRAM_API_HASH=...
    export TELEGRAM_BOT_TOKEN=...   # from @BotFather

The send/edit/delete round-trip additionally needs a chat the bot may
write to (a private chat someone opened with the bot via /start, or a
group it is member of):

    export TELEGRAM_TEST_CHAT_ID=...    # numeric id or @username
"""

from __future__ import annotations

import asyncio
import os

import pytest
from oxigram import Client

API_ID = os.environ.get("TELEGRAM_API_ID")
API_HASH = os.environ.get("TELEGRAM_API_HASH")
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TEST_CHAT = os.environ.get("TELEGRAM_TEST_CHAT_ID")

pytestmark = pytest.mark.skipif(
    not (API_ID and API_HASH and BOT_TOKEN),
    reason="live Telegram credentials not set "
    "(TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_BOT_TOKEN)",
)


def make_client(tmp_path, name="live_test"):
    return Client(
        name,
        api_id=int(API_ID),
        api_hash=API_HASH,
        bot_token=BOT_TOKEN,
        workdir=str(tmp_path),
        workers=1,
    )


def test_sign_in_and_get_me(tmp_path):
    async def main():
        app = make_client(tmp_path)
        async with app:
            assert app.me is not None
            assert app.me.is_bot is True
            assert app.me.id == app.id
            assert app.me.username == app.username

            me = await app.get_me()
            assert me.id == app.me.id
            assert me.is_bot is True

            # starting twice is a client error, like Pyrogram
            with pytest.raises(ConnectionError):
                await app.start()

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_send_edit_delete_roundtrip(tmp_path):
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path)
        async with app:
            sent = await app.send_message(chat_id, "oxigram live test")
            assert sent.id is not None
            assert sent.text == "oxigram live test"
            assert sent.outgoing is True

            edited = await app.edit_message_text(chat_id, sent.id, "oxigram live test (edited)")
            assert isinstance(edited, type(sent))
            assert edited.id == sent.id
            assert edited.text == "oxigram live test (edited)"

            assert await app.delete_messages(chat_id, [sent.id]) is True

    asyncio.run(main())
