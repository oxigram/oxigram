"""Live echo bot for manual testing against real Telegram.

Same shape as examples/echo_bot.py, but with logging and activity prints so the
run can be monitored while messages arrive.

    TELEGRAM_API_ID=... TELEGRAM_API_HASH=... TELEGRAM_BOT_TOKEN=... \
        python examples/echo_test.py
"""

from __future__ import annotations

import logging
import os

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

from pyrogram import Client, filters  # noqa: E402
from pyrogram.types import Message  # noqa: E402


def env_int(name: str) -> int | None:
    value = os.environ.get(name)
    return int(value) if value else None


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


@app.on_message(filters.text & ~filters.command("start"))
async def echo(client: Client, message: Message):
    if message.from_user is None:
        return
    who = message.from_user.username or message.from_user.first_name or "?"
    print(f"[in] {who}: {message.text}", flush=True)
    await message.reply(message.text or "", quote=False)


app.run()
