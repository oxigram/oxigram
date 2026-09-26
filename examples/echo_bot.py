"""The canonical Pyrogram echo bot — running on oxigram.

This file is written *exactly* as a Pyrogram bot: it imports ``pyrogram``,
uses ``Client``, ``filters``, ``filters.command`` and ``Message.reply_text``.
The ``pyrogram`` package it resolves to is oxigram's shim.

Run for real (needs credentials from https://my.telegram.org and @BotFather):
    export TELEGRAM_API_ID=... TELEGRAM_API_HASH=... TELEGRAM_BOT_TOKEN=...
    python examples/echo_bot.py

Run offline against the scripted session (no credentials, no network):
    OXIGRAM_FAKE_NATIVE=examples/fake_session.jsonl python examples/echo_bot.py
"""

from __future__ import annotations

import os

from pyrogram import Client, filters
from pyrogram.types import Message


def env_int(name: str) -> int | None:
    value = os.environ.get(name)
    return int(value) if value else None


app = Client(
    "echo_bot",
    api_id=env_int("TELEGRAM_API_ID"),
    api_hash=os.environ.get("TELEGRAM_API_HASH"),
    bot_token=os.environ.get("TELEGRAM_BOT_TOKEN"),
)


@app.on_message(filters.command("start"))
async def start(client: Client, message: Message):
    name = message.from_user.first_name if message.from_user else "there"
    await message.reply_text(f"Hi {name}! Send me any text and I'll echo it back.")


@app.on_message(filters.command("help"))
async def help_command(client: Client, message: Message):
    await message.reply("Commands: /start, /help — anything else gets echoed back.", quote=False)


@app.on_message(filters.text & ~filters.command(["start", "help"]))
async def echo(client: Client, message: Message):
    text = message.text or ""
    await message.reply(text, quote=False)


app.run()
