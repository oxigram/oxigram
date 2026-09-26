"""The same echo bot, using oxigram's own imports.

Oxigram's API mirrors Pyrogram's on purpose — this is what the same bot looks
like without the compatibility shim.
"""

from __future__ import annotations

import os

from oxigram import Client, filters
from oxigram.types import Message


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
    await message.reply_text(f"Hi {name}!")


@app.on_message(filters.text & ~filters.command("start"))
async def echo(client: Client, message: Message):
    text = message.text or ""
    await message.reply(text, quote=False)


app.run()
