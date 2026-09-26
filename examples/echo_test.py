"""Live echo bot for manual testing against real Telegram.

Same shape as examples/echo_bot.py, but with logging and activity prints so the
run can be monitored while messages arrive.

    TELEGRAM_API_ID=... TELEGRAM_API_HASH=... TELEGRAM_BOT_TOKEN=... \
        python examples/echo_test.py
"""

from __future__ import annotations

import logging
import os
import struct
import zlib

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

from pyrogram import Client, filters  # noqa: E402
from pyrogram.enums import MessageMediaType  # noqa: E402
from pyrogram.types import Message  # noqa: E402


def env_int(name: str) -> int | None:
    value = os.environ.get(name)
    return int(value) if value else None


def png_bytes(width=64, height=64) -> bytes:
    """A small valid PNG (solid color), stdlib only."""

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


app = Client(
    # OXIGRAM_SESSION_NAME selects which <name>.oxigram.session to use
    os.environ.get("OXIGRAM_SESSION_NAME", "echo_test"),
    api_id=env_int("TELEGRAM_API_ID"),
    api_hash=os.environ.get("TELEGRAM_API_HASH"),
    bot_token=os.environ.get("TELEGRAM_BOT_TOKEN"),
)


@app.on_message(filters.command("start"))
async def start(client: Client, message: Message):
    who = (message.from_user.username or message.from_user.id) if message.from_user else "?"
    print(f"[in] /start from {who}", flush=True)
    await message.reply_text("oxigram is alive — send me any text and I'll echo it back.")


@app.on_message(filters.command("photo"))
async def photo(client: Client, message: Message):
    """Send a photo: an upload from bytes, then the resend by file_id."""
    sent = await message.reply_photo(png_bytes(), caption="uploaded from bytes", quote=True)
    if sent.photo is None or not sent.photo.file_id:
        return
    file_id = sent.photo.file_id
    await message.reply_photo(file_id, caption="resent by file_id — no upload", quote=False)
    print(f"[out] photo: {sent.photo.width}x{sent.photo.height} {file_id=}", flush=True)


@app.on_message(filters.photo)
async def echo_photo(client: Client, message: Message):
    if message.from_user is None or message.photo is None:
        return
    print(
        f"[in] photo from {message.from_user.username or message.from_user.id}: "
        f"{message.photo.width}x{message.photo.height}, {message.photo.file_size} bytes",
        flush=True,
    )
    await message.reply_text(
        f"photo received: {message.photo.width}x{message.photo.height} "
        f"({message.photo.file_size} bytes), media={message.media == MessageMediaType.PHOTO}",
        quote=True,
    )


@app.on_message(filters.text & ~filters.command("start") & ~filters.command("photo"))
async def echo(client: Client, message: Message):
    if message.from_user is None:
        return
    who = message.from_user.username or message.from_user.first_name or "?"
    print(f"[in] {who}: {message.text}", flush=True)
    await message.reply(message.text or "", quote=False)


app.run()
