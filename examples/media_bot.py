"""A media showcase bot — the full client surface on Pyrogram imports.

Covers the document media tier (send by path/bytes/URL/file_id, with
thumbs), streaming downloads, the Pyrogram parse-mode dialect, and the
raw TL escape hatch. Written exactly as a Pyrogram bot; the ``pyrogram``
package it resolves to is oxigram's shim.

Run (needs credentials from https://my.telegram.org and @BotFather):
    export TELEGRAM_API_ID=... TELEGRAM_API_HASH=... TELEGRAM_BOT_TOKEN=...
    python examples/media_bot.py
"""

from __future__ import annotations

import io
import os
import struct
import tempfile
import zlib

from pyrogram import Client, filters
from pyrogram.types import Message


def env_int(name: str) -> int | None:
    value = os.environ.get(name)
    return int(value) if value else None


LAST_ANIMATION: dict = {}

app = Client(
    "media_bot",
    api_id=env_int("TELEGRAM_API_ID"),
    api_hash=os.environ.get("TELEGRAM_API_HASH"),
    bot_token=os.environ.get("TELEGRAM_BOT_TOKEN"),
)


def png_bytes(width=64, height=64) -> bytes:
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


@app.on_message(filters.command("start"))
async def start(client: Client, message: Message):
    await message.reply_text(
        "Media tier demo:\n"
        "/png — send a photo (bytes) and download it back\n"
        "/gif — send an animation (bytes + thumb)\n"
        "/doc — send a document (path)\n"
        "/video — send a video by file_id (send /gif first)\n"
        "/styled — the Pyrogram parse-mode dialect\n"
        "/raw — the raw TL escape hatch",
        quote=False,
    )


@app.on_message(filters.command("png"))
async def png(client: Client, message: Message):
    """Send a photo from bytes, then download it back into memory."""
    sent = await message.reply_photo(png_bytes(), caption="made with zlib", quote=False)
    assert sent.photo is not None
    file_id = sent.photo.file_id or ""
    data = await sent.download(in_memory=True)
    assert isinstance(data, io.BytesIO)
    await message.reply_text(
        f"photo file_id: {file_id[:32]}…\ndownloaded {len(data.getvalue())} bytes back into memory",
        quote=False,
    )


@app.on_message(filters.command("gif"))
async def gif(client: Client, message: Message):
    """Send an animation with a thumbnail (the document family)."""
    sent = await message.reply_animation(
        png_bytes(),
        thumb=io.BytesIO(png_bytes(32, 32)),
        duration=1,
        width=64,
        height=64,
        caption="an **animated** thing",
        quote=False,
    )
    assert sent.animation is not None
    LAST_ANIMATION["file_id"] = sent.animation.file_id
    await message.reply_text("animation sent — try /video", quote=False)


@app.on_message(filters.command("video"))
async def video(client: Client, message: Message):
    """Re-send the last animation as a video, by its packed file_id."""
    file_id = LAST_ANIMATION.get("file_id")
    if not file_id:
        await message.reply_text("send /gif first", quote=False)
        return
    sent = await message.reply_video(file_id, caption="resent by file_id", quote=False)
    assert sent.video is not None
    await message.reply_text(f"video file_id: {sent.video.file_id[:32]}…", quote=False)


@app.on_message(filters.command("doc"))
async def doc(client: Client, message: Message):
    """Send a document from a path, then stream it back chunk by chunk."""
    directory = tempfile.mkdtemp(prefix="oxigram_media_demo_")
    path = os.path.join(directory, "demo.txt")
    with open(path, "w") as file:
        file.write("oxigram document tier demo\n" * 64)

    sent = await message.reply_document(path, caption="a plain file", quote=False)
    assert sent.document is not None

    # the streaming download: get_file yields chunks
    total = 0
    async for chunk in client.get_file(sent.document.file_id, chunk_size=65536):
        total += len(chunk)
    await message.reply_text(f"streamed {total} bytes back in chunks", quote=False)


@app.on_message(filters.command("styled"))
async def styled(client: Client, message: Message):
    """The Pyrogram dialect: combined markdown+HTML in the DEFAULT mode."""
    sent = await message.reply_text(
        "**bold** __italic__ --underline-- ~~strike~~ ||spoiler||\n"
        "`code` and a [link](https://example.com) plus <b>html</b> — mixed",
        quote=False,
    )
    kinds = ", ".join(entity.type for entity in sent.entities or [])
    await message.reply_text(f"entities on the wire: {kinds}", quote=False)


@app.on_message(filters.command("raw"))
async def raw(client: Client, message: Message):
    """The raw-TL escape hatch: invoke a raw TL function."""
    # the lazy raw namespace (its classes build on first access)
    from pyrogram.raw import functions  # type: ignore[attr-defined]

    state = await client.invoke(functions.updates.GetState())
    await message.reply_text(
        f"raw updates.getState → pts {state.pts}, qts {state.qts}, date {state.date}",
        quote=False,
    )


app.run()
