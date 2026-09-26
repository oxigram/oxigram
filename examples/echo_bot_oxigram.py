"""The same echo bot, using oxigram's own imports.

Oxigram's API mirrors Pyrogram's on purpose — this is what the same bot looks
like without the compatibility shim.
"""

import os

from oxigram import Client, filters
from oxigram.types import Message

app = Client(
    "echo_bot",
    api_id=os.environ.get("TELEGRAM_API_ID"),
    api_hash=os.environ.get("TELEGRAM_API_HASH"),
    bot_token=os.environ.get("TELEGRAM_BOT_TOKEN"),
)


@app.on_message(filters.command("start"))
async def start(client: Client, message: Message):
    await message.reply_text(f"Hi {message.from_user.first_name}!")


@app.on_message(filters.text & ~filters.command("start"))
async def echo(client: Client, message: Message):
    await message.reply(message.text, quote=False)


app.run()
