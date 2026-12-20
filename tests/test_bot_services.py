"""Bots, communities and TON, past Pyrogram 2.0.106: the managed-bot,
community and TON-wallet-transfer service messages, TON address entities,
and what the shims see."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageEntityType, MessageServiceType
from oxigram.types import Message


def message(cls=oxigram.Client, **fields):
    app = cls("t_bot_services", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update({"text": None, **fields})
    return app, Message._from_dict(app, data)


def test_managed_bot_created():
    app, msg = message(
        service="managed_bot_created",
        managed_bot_created={"bot": {"v": 1, "id": 5, "is_bot": True, "first_name": "Helper"}},
    )
    assert msg.service is MessageServiceType.MANAGED_BOT_CREATED
    assert msg.managed_bot_created.bot.id == 5
    assert asyncio.run(filters.managed_bot_created(app, msg))


def test_community_services():
    app, msg = message(
        service="community_chat_added",
        community_chat_added={"community": {"id": 77, "name": "Hub"}},
    )
    assert msg.service is MessageServiceType.COMMUNITY_CHAT_ADDED
    community = msg.community_chat_added.community
    assert (community.id, community.name) == (77, "Hub")
    assert asyncio.run(filters.community_chat_added(app, msg))

    app, msg = message(service="community_chat_removed", community_chat_removed={})
    assert msg.service is MessageServiceType.COMMUNITY_CHAT_REMOVED
    assert msg.community_chat_removed is not None
    assert asyncio.run(filters.community_chat_removed(app, msg))

    app, msg = message(
        service="community_chat_joined",
        community_chat_joined={"community": {"id": 78, "name": None}},
    )
    assert msg.service is MessageServiceType.COMMUNITY_CHAT_JOINED
    assert msg.community_chat_joined.community.name is None
    assert asyncio.run(filters.community_chat_joined(app, msg))


def test_ton_wallet_transfer():
    app, msg = message(
        service="ton_wallet_transfer",
        ton_wallet_transfer={
            "transaction_id": "tx1",
            "peer_address": "UQAbc",
            "amount": "1500000000",
            "comment": None,
        },
    )
    assert msg.service is MessageServiceType.TON_WALLET_TRANSFER
    transfer = msg.ton_wallet_transfer
    assert (transfer.transaction_id, transfer.peer_address, transfer.amount) == (
        "tx1",
        "UQAbc",
        "1500000000",
    )
    assert transfer.comment is None
    assert asyncio.run(filters.ton_wallet_transfer(app, msg))


def test_ton_address_entities():
    entities = [
        {"type": "ton_address", "offset": 4, "length": 5},
        {"type": "bold", "offset": 0, "length": 3},
    ]
    _, msg = message(text="pay UQAbc", entities=entities)
    assert [entity.type for entity in msg.entities] == [
        MessageEntityType.TON_ADDRESS,
        MessageEntityType.BOLD,
    ]
    # a TON address has no markup of its own
    assert msg.text.html == "<b>pay</b> UQAbc"
    _, msg = message(pyrogram.Client, text="pay UQAbc", entities=entities)
    assert [entity.type for entity in msg.entities] == [MessageEntityType.BOLD]


def test_the_shims_see_no_new_kinds():
    _, msg = message(
        pyrogram.Client,
        service="community_chat_joined",
        community_chat_joined={"community": {"id": 78}},
    )
    assert msg.service is None
    _, msg = message(
        pyrogram.Client,
        service="ton_wallet_transfer",
        ton_wallet_transfer={"transaction_id": "", "peer_address": "x", "amount": "1"},
    )
    assert msg.service is None
