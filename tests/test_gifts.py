"""Gifts, past Pyrogram 2.0.106: the gift, unique-gift and gift-upgrade-sent
service messages, and what the shims see of them."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageEntityType, MessageServiceType
from oxigram.types import Gift, Message, Sticker, UniqueGift

STICKER = {
    "v": 1,
    "file_id": "CAAD",
    "file_unique_id": "AgAD",
    "width": 512,
    "height": 512,
    "is_animated": True,
    "emoji": "🎁",
    "set_name": "gifts",
}
CHANNEL = {"v": 1, "id": -1009, "type": "channel", "title": "Gifts Inc"}
GIFT = {
    "v": 1,
    "id": "5170145012310081615",
    "sticker": STICKER,
    "star_count": 50,
    "upgrade_star_count": 25,
    "is_premium": True,
    "has_colors": True,
    "total_count": 100,
    "remaining_count": 10,
    "background": {"center_color": 1, "edge_color": 2, "text_color": 3},
    "unique_gift_variant_count": 40,
    "publisher_chat": CHANNEL,
}
UNIQUE_GIFT = {
    "v": 1,
    "gift_id": "5170145012310081615",
    "base_name": "Plush Pepe",
    "name": "PlushPepe-12",
    "number": 12,
    "model": {"name": "Gold", "sticker": STICKER, "rarity_per_mille": 0, "rarity": "epic"},
    "symbol": {"name": "Star", "sticker": STICKER, "rarity_per_mille": 15},
    "backdrop": {
        "name": "Night",
        "colors": {"center_color": 10, "edge_color": 11, "symbol_color": 12, "text_color": 13},
        "rarity_per_mille": 20,
    },
    "is_burned": True,
    "colors": {
        "model_custom_emoji_id": "555",
        "symbol_custom_emoji_id": "666",
        "light_theme_main_color": 1,
        "light_theme_other_colors": [2],
        "dark_theme_main_color": 3,
        "dark_theme_other_colors": [4],
    },
}
TEXT = {
    "text": "Enjoy",
    "entities": [
        {"type": "bold", "offset": 0, "length": 5},
        {"type": "date_time", "offset": 0, "length": 1},
    ],
}


def message(cls=oxigram.Client, **fields):
    app = cls("t_gifts", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update(text=None, **fields)
    return app, Message._from_dict(app, data)


def test_gift_service():
    app, msg = message(
        service="gift",
        gift={
            "gift": GIFT,
            "owned_gift_id": "42",
            "convert_star_count": 40,
            "can_be_upgraded": True,
            "is_private": True,
            "unique_gift_number": 77,
            **TEXT,
        },
    )
    assert msg.service is MessageServiceType.GIFT
    info = msg.gift
    assert (info.owned_gift_id, info.convert_star_count, info.unique_gift_number) == ("42", 40, 77)
    assert info.can_be_upgraded and info.is_private and not info.is_upgrade_separate
    assert info.text == "Enjoy"
    assert [entity.type for entity in info.entities] == [
        MessageEntityType.BOLD,
        MessageEntityType.DATE_TIME,
    ]
    gift = info.gift
    assert isinstance(gift, Gift)
    assert isinstance(gift.sticker, Sticker)
    assert (gift.sticker.emoji, gift.sticker.set_name) == ("🎁", "gifts")
    assert (gift.id, gift.star_count, gift.upgrade_star_count) == ("5170145012310081615", 50, 25)
    assert (gift.total_count, gift.remaining_count, gift.personal_total_count) == (100, 10, None)
    assert gift.background.text_color == 3
    assert gift.is_premium and gift.has_colors
    assert gift.publisher_chat.title == "Gifts Inc"
    assert asyncio.run(filters.gift(app, msg))
    assert asyncio.run(filters.service(app, msg))
    assert not asyncio.run(filters.unique_gift(app, msg))


def test_gift_upgrade_sent_service():
    app, msg = message(
        service="gift_upgrade_sent",
        gift_upgrade_sent={
            "gift": GIFT,
            "prepaid_upgrade_star_count": 25,
            "is_upgrade_separate": True,
        },
    )
    assert msg.service is MessageServiceType.GIFT_UPGRADE_SENT
    assert msg.gift is None
    info = msg.gift_upgrade_sent
    assert (info.prepaid_upgrade_star_count, info.is_upgrade_separate) == (25, True)
    assert info.text is None and info.entities is None
    assert asyncio.run(filters.gift_upgrade_sent(app, msg))
    assert not asyncio.run(filters.gift(app, msg))


def test_unique_gift_service():
    app, msg = message(
        service="unique_gift",
        unique_gift={
            "gift": UNIQUE_GIFT,
            "origin": "resale",
            "last_resale_currency": "XTR",
            "last_resale_amount": 300,
            "owned_gift_id": "42",
            "transfer_star_count": 100,
            "next_transfer_date": 1750000000,
            **TEXT,
        },
    )
    assert msg.service is MessageServiceType.UNIQUE_GIFT
    info = msg.unique_gift
    assert (info.origin, info.last_resale_currency, info.last_resale_amount) == (
        "resale",
        "XTR",
        300,
    )
    assert (info.owned_gift_id, info.transfer_star_count) == ("42", 100)
    assert info.next_transfer_date is not None
    assert info.text == "Enjoy" and not info.is_private
    gift = info.gift
    assert isinstance(gift, UniqueGift)
    assert (gift.base_name, gift.name, gift.number) == ("Plush Pepe", "PlushPepe-12", 12)
    assert (gift.model.name, gift.model.rarity, gift.model.rarity_per_mille) == ("Gold", "epic", 0)
    assert gift.model.sticker.emoji == "🎁"
    assert gift.symbol.rarity_per_mille == 15
    assert gift.backdrop.colors.symbol_color == 12
    assert gift.colors.dark_theme_other_colors == [4]
    assert gift.is_burned and not gift.is_from_blockchain
    assert gift.publisher_chat is None
    assert asyncio.run(filters.unique_gift(app, msg))


def test_the_shims_see_no_gifts():
    _, msg = message(pyrogram.Client, service="gift", gift={"gift": GIFT, **TEXT})
    assert msg.service is None
    _, msg = message(
        pyrogram.Client,
        service="unique_gift",
        unique_gift={"gift": UNIQUE_GIFT, "origin": "upgrade"},
    )
    assert msg.service is None
    _, msg = message(
        pyrogram.Client,
        service="gift_upgrade_sent",
        gift_upgrade_sent={"gift": GIFT},
    )
    assert msg.service is None
