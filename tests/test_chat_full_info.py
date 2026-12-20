"""The ChatFullInfo fields of Bot API 10.2-10.4 that get_chat fills:
community, ton_wallet_card and share_theme, and the share theme backdrops."""

from __future__ import annotations

import oxigram
from conftest import NativeRecorder
from oxigram.types import (
    Chat,
    ChatShareThemeBackdrops,
    ChatShareThemeEmoji,
    ChatShareThemeUniqueGift,
    Community,
    EmojiTypeCustomEmoji,
    EmojiTypeEmoji,
    StoryAreaPosition,
    TonNft,
    TonWalletCard,
    UniqueGift,
)
from test_message_effects import run

NFT = {
    "address": "EQnft",
    "collection_address": "EQcoll",
    "index": "7",
    "name": "Cat #7",
    "description": "",
    "attributes": [{"trait_type": "Fur", "value": "Gold"}],
    "gift": None,
}
POSITION = {"x": 50.0, "y": 40.0, "width": 10.0, "height": 12.0, "rotation": 0.0}
GIFT = {"v": 1, "gift_id": "1", "base_name": "Cat", "name": "Cat-7", "number": 7}
CHAT = {"v": 1, "id": 42, "type": "private", "first_name": "Alice", "pinned_message_id": None}


def _get_chat(**fields):
    app = oxigram.Client("t_chat_full_info", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"get_chat": {**CHAT, **fields}})
    object.__setattr__(app, "_client", native)
    chat = run(app.get_chat(42))
    assert isinstance(chat, Chat)
    return chat


def test_get_chat_fills_community_wallet_card_and_share_theme():
    chat = _get_chat(
        community={"id": 77, "name": "Hub"},
        ton_wallet_card={
            "address": "UQwallet",
            "amount": "2500000000",
            "stickers": [{"position": POSITION, "nft": NFT}],
            "background_nft_address": "EQnft",
        },
        share_theme={
            "type": "emoji",
            "emojis": [
                {"type": "emoji", "emoji": "🔥"},
                {"type": "custom_emoji", "custom_emoji_id": "99"},
            ],
            "background_backdrop_id": 4,
        },
    )
    assert isinstance(chat.community, Community)
    assert (chat.community.id, chat.community.name) == (77, "Hub")
    card = chat.ton_wallet_card
    assert isinstance(card, TonWalletCard)
    assert (card.address, card.amount, card.background_nft_address) == (
        "UQwallet",
        "2500000000",
        "EQnft",
    )
    sticker = card.stickers[0]
    assert isinstance(sticker.position, StoryAreaPosition) and sticker.position.x == 50.0
    assert isinstance(sticker.nft, TonNft) and sticker.nft.name == "Cat #7"
    assert sticker.nft.attributes is not None and sticker.nft.attributes[0].value == "Gold"
    assert sticker.nft.gift is None
    theme = chat.share_theme
    assert isinstance(theme, ChatShareThemeEmoji)
    assert theme.background_backdrop_id == 4
    assert isinstance(theme.emojis[0], EmojiTypeEmoji) and theme.emojis[0].emoji == "🔥"
    assert isinstance(theme.emojis[1], EmojiTypeCustomEmoji)
    assert theme.emojis[1].custom_emoji_id == "99"


def test_unique_gift_share_themes():
    chat = _get_chat(share_theme={"type": "unique_gift", "gift": GIFT})
    assert isinstance(chat.share_theme, ChatShareThemeUniqueGift)
    assert isinstance(chat.share_theme.gift, UniqueGift)
    assert chat.share_theme.gift.name == "Cat-7"
    publisher = {"v": 1, "id": -10010, "type": "channel", "title": "Shop"}
    chat = _get_chat(
        share_theme={"type": "unique_gift", "gift": {**GIFT, "publisher_chat": publisher}}
    )
    assert isinstance(chat.share_theme, ChatShareThemeUniqueGift)
    assert chat.share_theme.gift.publisher_chat is not None
    assert chat.share_theme.gift.publisher_chat._bound_client() is not None


def test_without_them_the_fields_are_none():
    chat = _get_chat(community=None, ton_wallet_card=None, share_theme=None)
    assert chat.community is None
    assert chat.ton_wallet_card is None
    assert chat.share_theme is None


def test_get_chat_share_theme_backdrops():
    app = oxigram.Client("t_chat_full_info", api_id=1, api_hash="h", workers=1)
    reply = {
        "backdrops": [
            {
                "id": 3,
                "name": "Sky",
                "colors": {
                    "center_color": 1,
                    "edge_color": 2,
                    "symbol_color": 3,
                    "text_color": 4,
                },
            }
        ]
    }
    native = NativeRecorder({"get_share_theme_backdrops": reply})
    object.__setattr__(app, "_client", native)
    backdrops = run(app.get_chat_share_theme_backdrops())
    assert isinstance(backdrops, ChatShareThemeBackdrops)
    backdrop = backdrops.backdrops[0]
    assert (backdrop.id, backdrop.name) == (3, "Sky")
    assert backdrop.colors is not None and backdrop.colors.symbol_color == 3
