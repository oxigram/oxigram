"""Gift methods past Pyrogram 2.0.106: the gifts on sale, sending gifts and
Telegram Premium, owned gifts, unique gifts, verifications and user emoji
statuses."""

from __future__ import annotations

from datetime import UTC, datetime

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.enums import MessageEntityType
from oxigram.types import (
    Gifts,
    MessageEntity,
    OwnedGiftRegular,
    OwnedGifts,
    OwnedGiftUnique,
    UniqueGift,
)
from test_message_effects import run

GIFT = {"v": 1, "id": "123", "star_count": 50, "sticker": None}
UNIQUE = {"v": 1, "gift_id": "123", "base_name": "Pepe", "name": "Pepe-1", "number": 1}


def _client(replies=None):
    app = oxigram.Client("t_gift_methods", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies or {})
    object.__setattr__(app, "_client", native)
    return app, native


def test_get_available_gifts():
    app, native = _client({"get_available_gifts": {"gifts": [GIFT]}})
    gifts = run(app.get_available_gifts())
    assert isinstance(gifts, Gifts)
    assert [(g.id, g.star_count) for g in gifts.gifts] == [("123", 50)]
    assert native.last("get_available_gifts").args == {}


def test_send_gift_to_a_user_or_a_channel():
    app, native = _client({"send_gift": None})
    assert run(app.send_gift("123", user_id=42, pay_for_upgrade=True, text="**hi**")) is True
    call = native.last("send_gift").args
    assert (call["chat_id"], call["gift_id"], call["pay_for_upgrade"]) == (42, 123, True)
    assert call["text"] == "hi"
    assert call["entities"][0]["type"] == "bold"

    run(app.send_gift(123, chat_id=-1001))
    call = native.last("send_gift").args
    assert (call["chat_id"], call["text"], call["entities"]) == (-1001, None, None)

    with pytest.raises(ValueError):
        run(app.send_gift("123"))
    with pytest.raises(ValueError):
        run(app.send_gift("123", user_id=1, chat_id=2))


def test_gift_premium_subscription():
    app, native = _client({"gift_premium_subscription": None})
    entity = MessageEntity(type=MessageEntityType.ITALIC, offset=0, length=5)
    assert run(app.gift_premium_subscription(42, 3, 1000, "Enjoy", text_entities=[entity]))
    call = native.last("gift_premium_subscription").args
    assert (call["user_id"], call["month_count"], call["star_count"]) == (42, 3, 1000)
    assert call["text"] == "Enjoy"
    assert call["entities"][0]["type"] == "italic"


def _owned_page():
    return {
        "total_count": 5,
        "next_offset": "n",
        "gifts": [
            {
                "type": "regular",
                "gift": GIFT,
                "owned_gift_id": "77",
                "sender_user": {"v": 1, "id": 42, "first_name": "Ann"},
                "send_date": 1000,
                "text": "hi",
                "entities": [{"type": "bold", "offset": 0, "length": 2}],
                "is_private": True,
                "is_saved": True,
                "can_be_upgraded": True,
                "convert_star_count": 40,
                "prepaid_upgrade_star_count": None,
                "unique_gift_number": 3,
            },
            {
                "type": "unique",
                "gift": UNIQUE,
                "owned_gift_id": None,
                "sender_user": None,
                "send_date": 2000,
                "is_saved": False,
                "can_be_transferred": True,
                "transfer_star_count": 10,
                "next_transfer_date": 3000,
            },
            {"type": "future", "gift": {}},
        ],
    }


def test_user_gifts_only_list_saved_ones():
    app, native = _client({"get_owned_gifts": _owned_page()})
    page = run(app.get_user_gifts(42, exclude_unique=True, sort_by_price=True, limit=500))
    assert isinstance(page, OwnedGifts)
    assert (page.total_count, page.next_offset) == (5, "n")
    regular, unique = page.gifts
    assert isinstance(regular, OwnedGiftRegular) and regular.type == "regular"
    assert regular.gift.id == "123" and regular.owned_gift_id == "77"
    assert regular.sender_user is not None and regular.sender_user.id == 42
    assert regular.send_date is not None
    assert regular.text == "hi" and regular.entities is not None
    assert regular.is_private and regular.is_saved and regular.can_be_upgraded
    assert (regular.convert_star_count, regular.unique_gift_number) == (40, 3)
    assert isinstance(unique, OwnedGiftUnique) and unique.type == "unique"
    assert unique.gift.name == "Pepe-1" and unique.sender_user is None
    assert unique.can_be_transferred and unique.transfer_star_count == 10
    assert unique.next_transfer_date is not None
    call = native.last("get_owned_gifts").args
    assert call["chat_id"] == 42 and call["limit"] == 100 and call["offset"] == ""
    assert call["business_connection_id"] is None
    assert call["filters"]["exclude_unsaved"] is True
    assert call["filters"]["exclude_unique"] is True
    assert call["filters"]["sort_by_price"] is True
    assert call["filters"]["exclude_saved"] is False


def test_chat_gifts_pass_their_filters():
    app, native = _client({"get_owned_gifts": {"total_count": 0, "gifts": []}})
    page = run(app.get_chat_gifts(-1001, exclude_saved=True, offset="o", limit=0))
    assert page.gifts == [] and page.next_offset is None
    call = native.last("get_owned_gifts").args
    assert (call["chat_id"], call["offset"], call["limit"]) == (-1001, "o", 1)
    assert call["filters"]["exclude_saved"] is True
    assert call["filters"]["exclude_unsaved"] is False


def test_get_unique_gift():
    app, native = _client({"get_unique_gift": UNIQUE})
    gift = run(app.get_unique_gift("Pepe-1"))
    assert isinstance(gift, UniqueGift) and gift.number == 1
    assert native.last("get_unique_gift").args == {"name": "Pepe-1"}
    app, _ = _client({"get_unique_gift": None})
    with pytest.raises(oxigram.errors.OxigramError):
        run(app.get_unique_gift("x"))


def test_verifications():
    app, native = _client({"set_custom_verification": True})
    assert run(app.verify_user(42, custom_description="[Partner](https://a.example)"))
    call = native.last("set_custom_verification").args
    assert (call["chat_id"], call["enabled"], call["custom_description"]) == (42, True, "Partner")
    assert call["entities"][0]["type"] == "text_link"
    assert run(app.verify_chat(-1001))
    call = native.last("set_custom_verification").args
    assert (call["chat_id"], call["enabled"], call["custom_description"]) == (-1001, True, None)
    assert run(app.remove_user_verification(42))
    assert native.last("set_custom_verification").args["enabled"] is False
    assert run(app.remove_chat_verification(-1001))
    call = native.last("set_custom_verification").args
    assert (call["chat_id"], call["enabled"]) == (-1001, False)


def test_set_user_emoji_status():
    app, native = _client({"set_user_emoji_status": True})
    until = datetime(2030, 1, 1, tzinfo=UTC)
    assert run(app.set_user_emoji_status(42, "5368324170671202286", until))
    call = native.last("set_user_emoji_status").args
    assert call == {
        "user_id": 42,
        "custom_emoji_id": 5368324170671202286,
        "until": int(until.timestamp()),
    }
    run(app.set_user_emoji_status(42, ""))
    assert native.last("set_user_emoji_status").args["custom_emoji_id"] is None
