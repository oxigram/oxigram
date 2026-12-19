"""Message reaction updates (past Pyrogram 2.0.106): the envelopes reach
their handlers and decorators as typed updates; raw handlers, which are
all a shim's client has for them, still get them."""

from __future__ import annotations

import asyncio

import oxigram
from oxigram.handlers import (
    MessageReactionCountUpdatedHandler,
    MessageReactionUpdatedHandler,
    RawUpdateHandler,
)
from oxigram.types import MessageReactionCountUpdated, MessageReactionUpdated

CHAT = {"v": 1, "id": -1007, "type": "supergroup", "title": "Team"}
USER = {"v": 1, "id": 42, "is_bot": False, "first_name": "Alice"}

REACTION = {
    "type": "message_reaction",
    "message_reaction": {
        "chat": CHAT,
        "message_id": 7,
        "date": 1750000000,
        "user": USER,
        "actor_chat": None,
        "old_reaction": [{"emoji": "👍"}],
        "new_reaction": [{"custom_emoji_id": 5}],
    },
}
COUNTS = {
    "type": "message_reaction_count",
    "message_reaction_count": {
        "chat": CHAT,
        "message_id": 7,
        "date": 1750000000,
        "reactions": [{"emoji": "🔥", "count": 4}],
    },
}


def process(app, envelope):
    asyncio.run(app.dispatcher._process({"v": 1, **envelope}))


def collect(app, handler_cls):
    seen = []

    async def callback(client, update):
        seen.append(update)

    app.add_handler(handler_cls(callback))
    return seen


def test_reaction_changes_reach_their_handler():
    app = oxigram.Client("t_reactions", api_id=1, api_hash="h", workers=1)
    seen = collect(app, MessageReactionUpdatedHandler)
    process(app, REACTION)
    (update,) = seen
    assert isinstance(update, MessageReactionUpdated)
    assert (update.chat.id, update.message_id, update.user.id) == (-1007, 7, 42)
    assert [r.emoji for r in update.old_reaction] == ["👍"]
    assert [r.custom_emoji_id for r in update.new_reaction] == [5]
    assert update.date is not None


def test_reaction_counts_reach_their_handler_through_the_decorator():
    app = oxigram.Client("t_reactions", api_id=1, api_hash="h", workers=1)
    seen = []

    @app.on_message_reaction_count()
    async def counts(client, update):
        seen.append(update)

    process(app, COUNTS)
    (update,) = seen
    assert isinstance(update, MessageReactionCountUpdated)
    assert [(r.emoji, r.count) for r in update.reactions] == [("🔥", 4)]


def test_shim_clients_keep_getting_them_as_raw_updates_only():
    import pyrogram
    from oxigram import raw

    app = pyrogram.Client("t_reactions", api_id=1, api_hash="h", workers=1)
    seen = []

    async def raw_callback(client, update, users, chats):
        seen.append(update)

    app.add_handler(RawUpdateHandler(raw_callback))
    app.add_handler(pyrogram.handlers.MessageHandler(raw_callback))
    # The core attaches the raw TL while a raw handler is registered; any
    # update serves as a stand-in here.
    raw_tl = {"raw": raw.types.UpdateConfig().write()}
    process(app, {**REACTION, **raw_tl})
    process(app, {**COUNTS, **raw_tl})
    assert len(seen) == 2  # the raw handler, once each; no message handler
    assert not hasattr(pyrogram.handlers, "MessageReactionUpdatedHandler")


def test_handlers_are_typed_apart():
    app = oxigram.Client("t_reactions", api_id=1, api_hash="h", workers=1)
    reactions = collect(app, MessageReactionUpdatedHandler)
    counts = collect(app, MessageReactionCountUpdatedHandler)
    process(app, COUNTS)
    assert (len(reactions), len(counts)) == (0, 1)
