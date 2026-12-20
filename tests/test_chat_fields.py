"""Chat, user and member fields past Pyrogram 2.0.106: colors, emoji
statuses, usernames, the full-chat details of ``get_chat``, bot
capabilities, and the newer member and administrator rights."""

from __future__ import annotations

from datetime import datetime

import oxigram
from conftest import envelope
from oxigram.types import Chat, Message, UniqueGiftColors

COLORS = {
    "model_custom_emoji_id": "11",
    "symbol_custom_emoji_id": "12",
    "light_theme_main_color": 0xFF0000,
    "light_theme_other_colors": [1],
    "dark_theme_main_color": 0xFF0000,
    "dark_theme_other_colors": [1],
}


def test_chat_colors_emoji_status_and_usernames():
    chat = Chat._from_dict(
        {
            "v": 1,
            "id": -1009,
            "type": "channel",
            "title": "News",
            "accent_color_id": 5,
            "background_custom_emoji_id": "99",
            "profile_accent_color_id": 2,
            "profile_background_custom_emoji_id": None,
            "emoji_status_custom_emoji_id": "77",
            "emoji_status_expiration_date": 1750000000,
            "active_usernames": ["news"],
            "unique_gift_colors": COLORS,
        }
    )
    assert chat is not None
    assert (chat.accent_color_id, chat.profile_accent_color_id) == (5, 2)
    assert chat.background_custom_emoji_id == "99"
    assert chat.profile_background_custom_emoji_id is None
    assert chat.emoji_status_custom_emoji_id == "77"
    assert isinstance(chat.emoji_status_expiration_date, datetime)
    assert chat.active_usernames == ["news"]
    assert isinstance(chat.unique_gift_colors, UniqueGiftColors)
    assert chat.unique_gift_colors.model_custom_emoji_id == "11"


def test_message_chats_carry_the_new_fields():
    app = oxigram.Client("t_chat_fields", api_id=1, api_hash="h", workers=1)
    data = envelope("hi")["message"]
    data["chat"].update(accent_color_id=3, active_usernames=["test_chat"])
    msg = Message._from_dict(app, data)
    assert msg.chat.accent_color_id == 3
    assert msg.chat.active_usernames == ["test_chat"]
    assert msg.chat.unique_gift_colors is None
