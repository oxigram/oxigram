"""Chat, user and member fields past Pyrogram 2.0.106: colors, emoji
statuses, usernames, the full-chat details of ``get_chat``, bot
capabilities, and the newer member and administrator rights."""

from __future__ import annotations

import asyncio
import inspect
from datetime import datetime

import oxigram
from conftest import envelope
from oxigram.types import Chat, Message, UniqueGiftColors


def run(value):
    """Await a coroutine; outside a loop the call already ran synchronously."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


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


def test_get_chat_fills_the_full_details():
    from conftest import NativeRecorder
    from oxigram.types import (
        AcceptedGiftTypes,
        Audio,
        Birthdate,
        BusinessOpeningHours,
        User,
        UserRating,
    )

    app = oxigram.Client("t_chat_fields", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(
        replies={
            "get_chat": {
                "v": 1,
                "id": 42,
                "type": "private",
                "first_name": "Alice",
                "birthdate": {"day": 2, "month": 3, "year": None},
                "business_intro": {"title": "Hi", "message": None, "sticker": None},
                "business_location": {
                    "address": "Main St",
                    "location": {"v": 1, "latitude": 1.5, "longitude": 2.5},
                },
                "business_opening_hours": {
                    "time_zone_name": "Europe/Rome",
                    "opening_hours": [{"opening_minute": 540, "closing_minute": 1020}],
                },
                "personal_chat": {"v": 1, "id": -10010, "type": "channel", "title": "Blog"},
                "accepted_gift_types": {
                    "unlimited_gifts": True,
                    "limited_gifts": False,
                    "unique_gifts": True,
                    "premium_subscription": True,
                    "gifts_from_channels": True,
                },
                "paid_message_star_count": 10,
                "rating": {"level": 2, "rating": 150, "current_level_rating": 100},
                "first_profile_audio": {"file_id": "a", "duration": 3, "title": "Song"},
                "guard_bot": {"v": 1, "id": 7, "is_bot": True, "first_name": "Guard"},
                "max_reaction_count": None,
                "pinned_message_id": None,
            }
        }
    )
    object.__setattr__(app, "_client", native)
    chat = run(app.get_chat(42))
    assert isinstance(chat, Chat)
    assert isinstance(chat.birthdate, Birthdate)
    assert (chat.birthdate.day, chat.birthdate.month, chat.birthdate.year) == (2, 3, None)
    assert chat.business_intro is not None and chat.business_intro.title == "Hi"
    assert chat.business_location is not None
    assert chat.business_location.location is not None
    assert chat.business_location.location.latitude == 1.5
    assert isinstance(chat.business_opening_hours, BusinessOpeningHours)
    assert chat.business_opening_hours.opening_hours[0].closing_minute == 1020
    assert chat.personal_chat is not None and chat.personal_chat.title == "Blog"
    assert chat.personal_chat._bound_client() is app
    assert isinstance(chat.accepted_gift_types, AcceptedGiftTypes)
    assert chat.accepted_gift_types.limited_gifts is False
    assert chat.paid_message_star_count == 10
    assert isinstance(chat.rating, UserRating) and chat.rating.next_level_rating is None
    assert isinstance(chat.first_profile_audio, Audio)
    assert chat.first_profile_audio.title == "Song"
    assert isinstance(chat.guard_bot, User) and chat.guard_bot.id == 7
    assert chat.parent_chat is None and chat.max_reaction_count is None


def test_users_carry_bot_capabilities_and_colors():
    from oxigram.types import User

    bot = User._from_dict(
        {
            "v": 1,
            "id": 7,
            "is_bot": True,
            "first_name": "Bot",
            "can_join_groups": True,
            "supports_inline_queries": False,
            "supports_join_request_queries": True,
            "active_usernames": ["the_bot"],
            "accent_color_id": 4,
            "unique_gift_colors": COLORS,
        }
    )
    assert bot is not None
    assert bot.can_join_groups is True
    assert bot.supports_inline_queries is False
    assert bot.supports_join_request_queries is True
    assert bot.can_manage_bots is None
    assert bot.active_usernames == ["the_bot"]
    assert bot.accent_color_id == 4
    assert isinstance(bot.unique_gift_colors, UniqueGiftColors)
    user = User._from_dict({"v": 1, "id": 8, "first_name": "U"})
    assert user is not None and user.can_join_groups is None and user.unique_gift_colors is None


# -- members and rights --------------------------------------------------------

# What the rights dicts held before the rights past Bot API 7.0 (the wire
# Pyrogram-style calls must keep sending).
PRIVILEGES_BEFORE = {
    "can_manage_chat",
    "can_delete_messages",
    "can_manage_video_chats",
    "can_restrict_members",
    "can_promote_members",
    "can_change_info",
    "can_invite_users",
    "can_post_messages",
    "can_edit_messages",
    "can_pin_messages",
    "is_anonymous",
    "can_manage_topics",
    "can_post_stories",
    "can_edit_stories",
    "can_delete_stories",
}
PERMISSIONS_BEFORE = {
    "can_send_messages",
    "can_send_media_messages",
    "can_send_other_messages",
    "can_send_polls",
    "can_add_web_page_previews",
    "can_change_info",
    "can_invite_users",
    "can_pin_messages",
}


def _rights_client(cls):
    from conftest import NativeRecorder

    app = cls("t_chat_fields", api_id=1, api_hash="h", workers=1)
    chat = {"v": 1, "id": -1007, "type": "supergroup", "title": "T"}
    native = NativeRecorder(default=chat)
    object.__setattr__(app, "_client", native)
    return app, native


def test_pyrogram_style_rights_send_what_they_did():
    import pyrogram

    app, native = _rights_client(pyrogram.Client)
    privileges = pyrogram.types.ChatPrivileges(can_delete_messages=True, can_pin_messages=True)
    run(app.promote_chat_member(-1007, 42, privileges))
    sent = native.last("promote_chat_member")["privileges"]
    assert set(sent) == PRIVILEGES_BEFORE
    assert sent["can_delete_messages"] and sent["can_pin_messages"]
    assert not sent["can_post_stories"]

    permissions = pyrogram.types.ChatPermissions(can_send_messages=True)
    run(app.set_chat_permissions(-1007, permissions))
    assert set(native.last("set_chat_permissions")["permissions"]) == PERMISSIONS_BEFORE
    run(app.restrict_chat_member(-1007, 42, permissions))
    assert set(native.last("restrict_chat_member")["permissions"]) == PERMISSIONS_BEFORE


def test_new_rights_travel_when_given():
    from oxigram.types import ChatPermissions, ChatPrivileges

    app, native = _rights_client(oxigram.Client)
    run(
        app.promote_chat_member(
            -1007, 42, ChatPrivileges(can_manage_tags=True, can_manage_direct_messages=True)
        )
    )
    sent = native.last("promote_chat_member")["privileges"]
    assert sent["can_manage_tags"] is True
    assert sent["can_manage_direct_messages"] is True
    assert "can_send_welcome_messages" not in sent

    permissions = ChatPermissions(can_send_messages=True, can_react_to_messages=False)
    run(app.set_chat_permissions(-1007, permissions))
    sent = native.last("set_chat_permissions")["permissions"]
    assert sent["can_react_to_messages"] is False
    assert "can_edit_tag" not in sent

    received = ChatPermissions._from_dict({"can_react_to_messages": True, "can_edit_tag": False})
    assert received is not None
    assert (received.can_react_to_messages, received.can_edit_tag) == (True, False)
    granted = ChatPrivileges._from_dict({"can_send_welcome_messages": True})
    assert granted is not None and granted.can_send_welcome_messages is True


def test_members_carry_their_tag_and_subscription():
    import pyrogram

    member = {
        "v": 1,
        "status": "member",
        "user": {"v": 1, "id": 42, "first_name": "A"},
        "joined_date": 1750000000,
        "tag": "vip",
        "subscription_until_date": 1760000000,
    }
    for cls, subscribed in ((oxigram.Client, True), (pyrogram.Client, False)):
        app, native = _rights_client(cls)
        native.default = member
        got = run(app.get_chat_member(-1007, 42))
        assert got.tag == "vip"
        assert (got.until_date is not None) is subscribed


def test_member_updates_say_how_the_user_joined():
    from oxigram.types import ChatMemberUpdated

    app = oxigram.Client("t_chat_fields", api_id=1, api_hash="h", workers=1)
    updated = ChatMemberUpdated._parse(
        app,
        {
            "chat": {"v": 1, "id": -1007, "type": "supergroup", "title": "T"},
            "from_user": {"v": 1, "id": 42},
            "date": 1750000000,
            "old_chat_member": None,
            "new_chat_member": None,
            "invite_link": None,
            "via_join_request": True,
            "via_chat_folder_invite_link": False,
        },
    )
    assert updated.via_join_request is True
    assert updated.via_chat_folder_invite_link is False
