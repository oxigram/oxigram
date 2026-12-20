"""Chat boost updates (past Pyrogram 2.0.106): added and removed boosts
reach their own handlers, a shim's client gets them as raw updates only,
and Client.get_user_chat_boosts lists a user's boosts."""

from __future__ import annotations

import asyncio
import inspect

import oxigram
import pyrogram
from conftest import NativeRecorder
from oxigram import raw
from oxigram.handlers import ChatBoostHandler, RawUpdateHandler, RemovedChatBoostHandler
from oxigram.types import (
    ChatBoostRemoved,
    ChatBoostSourceGiftCode,
    ChatBoostSourceGiveaway,
    ChatBoostSourcePremium,
    ChatBoostUpdated,
    UserChatBoosts,
)

CHANNEL = {"v": 1, "id": -1007, "type": "channel", "title": "News"}
USER = {"v": 1, "id": 42, "is_bot": False, "first_name": "Alice"}
BOOST = {
    "boost_id": "b1",
    "add_date": 1750000000,
    "expiration_date": 1760000000,
    "source": {"source": "premium", "user": USER},
}
ADDED = {"type": "chat_boost", "chat_boost": {"chat": CHANNEL, "boost": BOOST}}
REMOVED = {
    "type": "removed_chat_boost",
    "removed_chat_boost": {
        "chat": CHANNEL,
        "boost_id": "b2",
        "remove_date": 1750000000,
        "source": {"source": "gift_code", "user": USER},
    },
}
RAW_TL = {"raw": raw.types.UpdateConfig().write()}


def process(app, update):
    asyncio.run(app.dispatcher._process({"v": 1, **update, **RAW_TL}))


def run(value):
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def test_added_boosts_reach_their_handler():
    app = oxigram.Client("t_boosts", api_id=1, api_hash="h", workers=1)
    seen = []

    @app.on_chat_boost()
    async def boosted(client, update):
        seen.append(update)

    process(app, ADDED)
    (update,) = seen
    assert isinstance(update, ChatBoostUpdated)
    assert update.chat.id == -1007
    assert update.boost.boost_id == "b1"
    assert update.boost.add_date is not None and update.boost.expiration_date is not None
    assert isinstance(update.boost.source, ChatBoostSourcePremium)
    assert update.boost.source.user.id == 42


def test_removed_boosts_reach_their_handler_only():
    app = oxigram.Client("t_boosts", api_id=1, api_hash="h", workers=1)
    added, removed = [], []

    async def on_added(client, update):
        added.append(update)

    async def on_removed(client, update):
        removed.append(update)

    app.add_handler(ChatBoostHandler(on_added))
    app.add_handler(RemovedChatBoostHandler(on_removed), group=1)
    process(app, REMOVED)
    assert added == []
    (update,) = removed
    assert isinstance(update, ChatBoostRemoved)
    assert (update.chat.id, update.boost_id) == (-1007, "b2")
    assert isinstance(update.source, ChatBoostSourceGiftCode)
    assert update.source.source == "gift_code"


def test_giveaway_sources():
    source = {
        "source": "giveaway",
        "giveaway_message_id": 9,
        "prize_star_count": 500,
        "is_unclaimed": True,
    }
    app = oxigram.Client("t_boosts", api_id=1, api_hash="h", workers=1)
    seen = []

    @app.on_chat_boost()
    async def boosted(client, update):
        seen.append(update)

    process(
        app,
        {
            "type": "chat_boost",
            "chat_boost": {"chat": CHANNEL, "boost": {**BOOST, "source": source}},
        },
    )
    giveaway = seen[0].boost.source
    assert isinstance(giveaway, ChatBoostSourceGiveaway)
    assert (giveaway.giveaway_message_id, giveaway.prize_star_count) == (9, 500)
    assert giveaway.is_unclaimed is True and giveaway.user is None


def test_shim_clients_get_them_as_raw_updates_only():
    app = pyrogram.Client("t_boosts", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append(update)

    async def other(client, update):
        seen.append(update)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.ChatMemberUpdatedHandler(other), group=1)
    process(app, ADDED)
    process(app, REMOVED)
    assert len(seen) == 2  # the raw handler, once each
    assert not hasattr(pyrogram.handlers, "ChatBoostHandler")


def test_get_user_chat_boosts():
    app = oxigram.Client("t_boosts", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"get_user_chat_boosts": {"v": 1, "boosts": [BOOST]}})
    object.__setattr__(app, "_client", native)
    boosts = run(app.get_user_chat_boosts(-1007, 42))
    call = native.last("get_user_chat_boosts")
    assert (call["chat_id"], call["user_id"]) == (-1007, 42)
    assert isinstance(boosts, UserChatBoosts)
    assert [boost.boost_id for boost in boosts.boosts] == ["b1"]
