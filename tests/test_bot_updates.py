"""Managed bot, subscription and stopped-generation updates (past Pyrogram
2.0.106) reach their own handlers; a shim's client gets them as raw
updates only."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from oxigram import raw
from oxigram.handlers import (
    ManagedBotHandler,
    RawUpdateHandler,
    StoppedMessageGenerationHandler,
    SubscriptionHandler,
)
from oxigram.types import BotSubscriptionUpdated, ManagedBotUpdated, MessageGenerationStopped

USER = {"v": 1, "id": 42, "is_bot": False, "first_name": "Alice"}
BOT = {"v": 1, "id": 43, "is_bot": True, "first_name": "Helper", "username": "helper_bot"}
MANAGED = {"type": "managed_bot", "managed_bot": {"user": USER, "bot": BOT}}
SUBSCRIPTION = {
    "type": "subscription",
    "subscription": {"user": USER, "invoice_payload": "plan-1", "state": "failed"},
}
STOPPED = {
    "type": "stopped_message_generation",
    "stopped_message_generation": {
        "chat": {"v": 1, "id": 42, "type": "private", "first_name": "Alice"},
        "message_thread_id": None,
        "draft_id": 77,
    },
}
RAW_TL = {"raw": raw.types.UpdateConfig().write()}


def process(app, update):
    asyncio.run(app.dispatcher._process({"v": 1, **update, **RAW_TL}))


def collect(app, handler_cls, group=0):
    seen = []

    async def callback(client, update):
        seen.append(update)

    app.add_handler(handler_cls(callback), group)
    return seen


def test_managed_bots_reach_their_handler():
    app = oxigram.Client("t_bot_updates", api_id=1, api_hash="h", workers=1)
    seen = collect(app, ManagedBotHandler)
    process(app, MANAGED)
    (update,) = seen
    assert isinstance(update, ManagedBotUpdated)
    assert (update.user.id, update.bot.username) == (42, "helper_bot")


def test_subscriptions_reach_their_decorator():
    app = oxigram.Client("t_bot_updates", api_id=1, api_hash="h", workers=1)
    seen = []

    @app.on_subscription()
    async def subscription(client, update):
        seen.append(update)

    process(app, SUBSCRIPTION)
    (update,) = seen
    assert isinstance(update, BotSubscriptionUpdated)
    assert (update.user.id, update.invoice_payload, update.state) == (42, "plan-1", "failed")


def test_stopped_generations_reach_their_handler_only():
    app = oxigram.Client("t_bot_updates", api_id=1, api_hash="h", workers=1)
    stopped = collect(app, StoppedMessageGenerationHandler)
    others = collect(app, SubscriptionHandler, group=1)
    process(app, STOPPED)
    assert others == []
    (update,) = stopped
    assert isinstance(update, MessageGenerationStopped)
    assert (update.chat.id, update.message_thread_id, update.draft_id) == (42, None, 77)


def test_shim_clients_get_them_as_raw_updates_only():
    app = pyrogram.Client("t_bot_updates", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append(update)

    async def other(client, update):
        seen.append(update)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.UserStatusHandler(other), group=1)
    app.add_handler(pyrogram.handlers.MessageHandler(other), group=2)
    for update in (MANAGED, SUBSCRIPTION, STOPPED):
        process(app, update)
    assert len(seen) == 3  # the raw handler, once each
    assert not hasattr(pyrogram.handlers, "ManagedBotHandler")
