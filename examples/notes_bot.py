"""A tour of handler groups, propagation, editing and deleting — Pyrogram style.

Group -1 holds an observer that sees every message first and lets it continue;
group 0 holds the command handlers; group 2 logs raw envelopes via
RawUpdateHandler. ``/save`` and ``/get`` manage a tiny notes dict.
"""

from __future__ import annotations

import os

from pyrogram import Client, filters
from pyrogram.handlers import MessageHandler, RawUpdateHandler
from pyrogram.types import Message


def env_int(name: str) -> int | None:
    value = os.environ.get(name)
    return int(value) if value else None


app = Client(
    "notes_bot",
    api_id=env_int("TELEGRAM_API_ID"),
    api_hash=os.environ.get("TELEGRAM_API_HASH"),
    bot_token=os.environ.get("TELEGRAM_BOT_TOKEN"),
)

NOTES: dict[str, str] = {}


async def observer(client: Client, message: Message):
    chat_id = message.chat.id if message.chat else "?"
    from_id = message.from_user.id if message.from_user else None
    print(f"[observer] chat={chat_id} from={from_id} text={message.text!r}")
    if not message.text:
        return  # a normal return ends THIS group only; group 0 still runs
    message.continue_propagation()  # pass to the remaining handlers of THIS group


app.add_handler(MessageHandler(observer), -1)


@app.on_message(filters.command("save"), group=0)
async def save(client: Client, message: Message):
    # message.command is ["/save", *args] — quoting supported, like Pyrogram
    command = message.command or []
    if len(command) < 3:
        await message.reply_text('Usage: /save key "some value"')
        return
    NOTES[command[1]] = " ".join(command[2:])
    await message.reply_text(f"Saved {command[1]!r}.")


@app.on_message(filters.command("get"), group=0)
async def get(client: Client, message: Message):
    command = message.command or []
    key = command[1] if len(command) > 1 else ""
    if key not in NOTES:
        await message.reply_text(f"No note named {key!r}.")
        return
    await message.reply_text(NOTES[key])


@app.on_message(filters.command("notes"), group=0)
async def notes(client: Client, message: Message):
    listing = "\n".join(f"• {k}" for k in NOTES) or "(empty)"
    await message.reply_text(listing)


@app.on_message(filters.command("typo"), group=0)
async def typo(client: Client, message: Message):
    sent = await message.reply_text("This mesage has a typo")
    await sent.edit_text("This message had a typo (edited)")


@app.on_message(filters.regex(r"^/purge"), group=0)
async def purge(client: Client, message: Message):
    await message.reply_text("deleting myself…")
    await message.delete()


@app.on_message(filters.text & filters.private, group=0)
async def catch_all(client: Client, message: Message):
    await message.reply("I only understand commands here.", quote=False)


async def raw_logger(client, update, users, chats):
    print(f"[raw] {type(update).__name__}")


app.add_handler(RawUpdateHandler(raw_logger), group=2)

app.run()
