"""Telegram Stars and gifts for user accounts, past Pyrogram 2.0.106: paid
reactions, Stars subscriptions, managing and reselling owned gifts, and
giveaway info."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.types import User
from test_message_effects import run


def _client(replies=None, me=None):
    app = oxigram.Client("t_user_stars", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies, default=True)
    object.__setattr__(app, "_client", native)
    app.me = me
    return app, native


def test_send_paid_reaction():
    app, native = _client()
    assert run(app.send_paid_reaction(-1001234567890, 42, 5)) is True
    assert native.last("send_paid_reaction").args == {
        "chat_id": -1001234567890,
        "message_id": 42,
        "star_count": 5,
        "anonymous": None,
    }
    run(app.send_paid_reaction(-1001234567890, 42, 1, anonymous=True))
    assert native.last("send_paid_reaction")["anonymous"] is True


def _subscription(sub_id):
    return {
        "v": 1,
        "id": sub_id,
        "chat": {"v": 1, "id": -1001234567890, "type": "channel", "title": "Club"},
        "expiration_date": 2000000000,
        "period": 2592000,
        "star_count": 50,
        "is_canceled": False,
        "is_expiring": True,
        "invite_link": "https://t.me/+abc",
    }


def test_star_subscriptions():
    pages = {
        "": {"subscriptions": [_subscription("a"), _subscription("b")], "next_offset": "n"},
        "n": {"subscriptions": [_subscription("c")], "next_offset": None},
    }
    app, native = _client({"get_star_subscriptions": lambda args: pages[args["offset"]]})

    async def collect(**kwargs):
        return [sub async for sub in app.get_star_subscriptions(**kwargs)]

    subs = run(collect())
    assert [sub.id for sub in subs] == ["a", "b", "c"]
    assert subs[0].chat.title == "Club"
    assert subs[0].star_count == 50 and subs[0].is_expiring is True
    assert subs[0].expiration_date.timestamp() == 2000000000
    assert subs[0].invite_link == "https://t.me/+abc"
    assert len(run(collect(limit=1))) == 1
    run(collect(expiring_only=True))
    assert native.last("get_star_subscriptions")["expiring_only"] is True

    assert run(app.edit_star_subscription("a", is_canceled=True)) is True
    assert native.last("edit_star_subscription").args == {
        "subscription_id": "a",
        "is_canceled": True,
    }


def test_show_and_hide_gifts():
    app, native = _client()
    assert run(app.show_gift("42")) is True
    assert native.last("save_gift").args == {"owned_gift_id": "42", "is_saved": True}
    run(app.hide_gift("-1001234567890_5"))
    assert native.last("save_gift").args == {
        "owned_gift_id": "-1001234567890_5",
        "is_saved": False,
    }


def test_gift_methods_without_a_business_connection():
    app, native = _client()
    assert run(app.convert_gift_to_stars(owned_gift_id="42")) is True
    assert native.last("convert_gift_to_stars").args == {
        "business_connection_id": None,
        "owned_gift_id": "42",
    }
    run(app.upgrade_gift(owned_gift_id="42", star_count=25))
    assert native.last("upgrade_gift").args == {
        "business_connection_id": None,
        "owned_gift_id": "42",
        "keep_original_details": False,
        "star_count": 25,
    }
    run(app.transfer_gift(owned_gift_id="43", new_owner_chat_id=777))
    assert native.last("transfer_gift").args == {
        "business_connection_id": None,
        "owned_gift_id": "43",
        "new_owner_chat_id": 777,
        "star_count": None,
    }
    # The business form is unchanged.
    run(app.convert_gift_to_stars("conn", "44"))
    assert native.last("convert_gift_to_stars").args == {
        "business_connection_id": "conn",
        "owned_gift_id": "44",
    }
    with pytest.raises(TypeError):
        run(app.convert_gift_to_stars())
    with pytest.raises(TypeError):
        run(app.transfer_gift(owned_gift_id="43"))


def test_user_accounts_get_owned_gift_ids():
    page = {"total_count": 0, "gifts": [], "next_offset": None}
    app, native = _client({"get_owned_gifts": page}, me=User(id=1, is_bot=False))
    run(app.get_user_gifts(1))
    assert native.last("get_owned_gifts")["with_ids"] is True
    run(app.get_chat_gifts(-1001234567890))
    assert native.last("get_owned_gifts")["with_ids"] is True
    bot, native = _client({"get_owned_gifts": page}, me=User(id=2, is_bot=True))
    run(bot.get_user_gifts(1))
    assert native.last("get_owned_gifts")["with_ids"] is False


def test_resale_gifts():
    unique = {
        "v": 1,
        "gift_id": "5170145012310081615",
        "base_name": "Plush Pepe",
        "name": "PlushPepe-12",
        "number": 12,
    }
    pages = {
        "": {
            "total_count": 3,
            "gifts": [
                {"v": 1, "gift": unique, "star_count": 900, "is_ton_only": False},
                {"v": 1, "gift": unique, "star_count": None, "is_ton_only": True},
            ],
            "next_offset": "n",
        },
        "n": {
            "total_count": 3,
            "gifts": [{"v": 1, "gift": unique, "star_count": 1000}],
            "next_offset": None,
        },
    }
    app, native = _client({"get_resale_gifts": lambda args: pages[args["offset"]]})

    async def collect(**kwargs):
        return [item async for item in app.search_gifts_for_resale(**kwargs)]

    items = run(collect(gift_id="5170145012310081615", sort_by_price=True))
    assert [item.star_count for item in items] == [900, None, 1000]
    assert items[0].gift.name == "PlushPepe-12"
    assert items[1].is_ton_only is True
    call = native.last("get_resale_gifts")
    assert call["gift_id"] == 5170145012310081615
    assert call["sort_by_price"] is True and call["sort_by_number"] is False

    assert run(app.set_gift_resale_price("42", 5000)) is True
    assert native.last("set_gift_resale_price").args == {
        "owned_gift_id": "42",
        "star_count": 5000,
    }
    run(app.set_gift_resale_price("42"))
    assert native.last("set_gift_resale_price")["star_count"] == 0


def test_send_resold_gift():
    app, native = _client(me=User(id=1, is_bot=False))
    assert run(app.send_resold_gift("https://t.me/nft/PlushPepe-12", star_count=900)) is True
    assert native.last("send_resold_gift").args == {
        "name": "PlushPepe-12",
        "new_owner_chat_id": 1,
        "star_count": 900,
    }
    run(app.send_resold_gift("PlushPepe-12", 777))
    assert native.last("send_resold_gift").args == {
        "name": "PlushPepe-12",
        "new_owner_chat_id": 777,
        "star_count": None,
    }
    with pytest.raises(ValueError):
        run(app.send_resold_gift("https://example.com/x y"))


def test_get_giveaway_info():
    app, native = _client(
        {
            "get_giveaway_info": {
                "v": 1,
                "is_completed": True,
                "creation_date": 1700000000,
                "actual_winners_selection_date": 1700086400,
                "is_winner": True,
                "gift_code": "code",
                "winner_count": 3,
                "activation_count": 1,
            }
        }
    )
    info = run(app.get_giveaway_info(-1001234567890, 42))
    assert native.last("get_giveaway_info").args == {"chat_id": -1001234567890, "message_id": 42}
    assert info.is_completed is True and info.is_winner is True
    assert info.gift_code == "code" and info.winner_count == 3
    assert info.actual_winners_selection_date.timestamp() == 1700086400
    assert info.is_participating is False
