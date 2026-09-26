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
import struct
import zlib

import pytest
from oxigram import Client
from oxigram.enums import MessageMediaType
from oxigram.types import Photo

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


def png_bytes(width=64, height=64):
    """A small valid PNG (solid color), built with the stdlib only."""

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    scanlines = b"".join(b"\x00" + bytes([0x30, 0x70, 0xC0]) * width for _ in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(scanlines))
        + chunk(b"IEND", b"")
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


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_send_photo_roundtrip(tmp_path):
    """The photo tier end to end: upload by path, reply, resend by file_id."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        photo_path = tmp_path / "live_test_photo.png"
        photo_path.write_bytes(png_bytes())

        app = make_client(tmp_path)
        async with app:
            sent = await app.send_photo(chat_id, str(photo_path), caption="oxigram live photo test")
            assert sent.id is not None
            assert sent.caption == "oxigram live photo test"
            assert sent.media == MessageMediaType.PHOTO
            assert isinstance(sent.photo, Photo)
            assert sent.photo.file_id
            assert sent.photo.width and sent.photo.height

            # the bound method, replying to the photo we just sent
            replied = await sent.reply_photo(png_bytes(), quote=True)
            assert replied.reply_to_message_id == sent.id
            assert isinstance(replied.photo, Photo)

            # the stateless resend: the packed file_id carries the identity
            resent = await app.send_photo(chat_id, sent.photo.file_id)
            assert isinstance(resent.photo, Photo)
            assert resent.photo.file_id

            # invalid file ids are Pyrogram's ValueError
            with pytest.raises(ValueError):
                await app.send_photo(chat_id, "not-a-file-id")

            assert await app.delete_messages(chat_id, [sent.id, replied.id, resent.id]) is True

    asyncio.run(main())
