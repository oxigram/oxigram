"""Chat boosts for user accounts past Pyrogram 2.0.106 (a chat's boost
status and boosts, the account's boost slots) and channel
recommendations."""

from __future__ import annotations

import asyncio

import oxigram
from conftest import NativeRecorder
from oxigram.types import (
    Chat,
    ChatBoost,
    ChatBoostSourceGiftCode,
    ChatBoostStatus,
    MyBoost,
    PrepaidGiveaway,
)
from test_message_effects import run

CHANNEL = {"v": 1, "id": -1001234567890, "type": "channel", "title": "News"}

STATUS = {
    "v": 1,
    "level": 2,
    "boost_count": 14,
    "gift_code_boost_count": 4,
    "current_level_boost_count": 10,
    "next_level_boost_count": 20,
    "premium_member_count": 25,
    "premium_member_percentage": 12.5,
    "boost_url": "https://t.me/boost/news",
    "is_boosted": True,
    "applied_slot_ids": [1],
    "prepaid_giveaways": [
        {"v": 1, "id": "9", "winner_count": 10, "month_count": 3, "date": 100},
        {"v": 1, "id": "10", "winner_count": 5, "star_count": 5000, "boost_count": 50},
    ],
}

MY_BOOSTS = [
    {"v": 1, "slot": 1, "chat": CHANNEL, "date": 10, "expiration_date": 20},
    {"v": 1, "slot": 2, "chat": None, "date": 0, "expiration_date": 0},
]


def _boost(n: int) -> dict:
    return {
        "v": 1,
        "boost_id": f"b{n}",
        "add_date": 10,
        "expiration_date": 20,
        "source": {"v": 1, "source": "gift_code", "user": {"v": 1, "id": 42}},
    }


def _client(replies=None):
    app = oxigram.Client("t_boost_methods", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies or {})
    object.__setattr__(app, "_client", native)
    return app, native


def test_get_boosts_status():
    app, native = _client({"get_boosts_status": STATUS})
    status = run(app.get_boosts_status(-1001234567890))
    assert isinstance(status, ChatBoostStatus)
    assert (status.level, status.boost_count, status.next_level_boost_count) == (2, 14, 20)
    assert (status.premium_member_count, status.premium_member_percentage) == (25, 12.5)
    assert status.is_boosted and status.applied_slot_ids == [1]
    premium, stars = status.prepaid_giveaways
    assert isinstance(premium, PrepaidGiveaway)
    assert (premium.month_count, premium.star_count, premium.date is not None) == (3, None, True)
    assert (stars.star_count, stars.boost_count, stars.date) == (5000, 50, None)
    assert native.last("get_boosts_status").args == {"chat_id": -1001234567890}


def test_get_boosts_pages_by_offset_and_stops_at_the_limit():
    pages = {
        "": {"count": 3, "boosts": [_boost(1), _boost(2)], "next_offset": "o2"},
        "o2": {"count": 3, "boosts": [_boost(3)], "next_offset": None},
    }
    app, native = _client({"get_boosts": lambda args: pages[args["offset"]]})

    async def collect(**kwargs):
        return [boost async for boost in app.get_boosts(-1001234567890, **kwargs)]

    boosts = asyncio.run(collect())
    assert [boost.boost_id for boost in boosts] == ["b1", "b2", "b3"]
    assert all(isinstance(boost, ChatBoost) for boost in boosts)
    assert isinstance(boosts[0].source, ChatBoostSourceGiftCode)
    assert [call.args["offset"] for call in native.calls] == ["", "o2"]
    assert native.calls[0].args == {
        "chat_id": -1001234567890,
        "offset": "",
        "limit": 100,
        "gifts": False,
    }

    native.calls.clear()
    boosts = asyncio.run(collect(limit=1, only_gift_codes=True))
    assert [boost.boost_id for boost in boosts] == ["b1"]
    assert native.calls[0].args["limit"] == 1 and native.calls[0].args["gifts"] is True


def test_get_my_boosts_and_apply_boost():
    app, native = _client({"get_my_boosts": MY_BOOSTS, "apply_boost": MY_BOOSTS})
    boosts = run(app.get_my_boosts())
    assert all(isinstance(boost, MyBoost) for boost in boosts)
    assert isinstance(boosts[0].chat, Chat) and boosts[0].chat.title == "News"
    assert boosts[1].chat is None and boosts[1].date is None
    assert native.last("get_my_boosts").args == {}

    assert len(run(app.apply_boost(-1001234567890))) == 2
    assert native.last("apply_boost").args == {"chat_id": -1001234567890, "slots": None}
    run(app.apply_boost(-1001234567890, slots=[2]))
    assert native.last("apply_boost").args["slots"] == [2]


def test_get_similar_channels():
    app, native = _client({"get_similar_channels": [CHANNEL]})
    (chat,) = run(app.get_similar_channels(-1001234567890))
    assert isinstance(chat, Chat) and chat.id == -1001234567890
    assert native.last("get_similar_channels").args == {"chat_id": -1001234567890}
    run(app.get_similar_channels())
    assert native.last("get_similar_channels").args == {"chat_id": None}
