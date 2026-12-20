"""Privacy settings of a user account, past Pyrogram 2.0.106 (which had no
privacy methods)."""

from __future__ import annotations

import oxigram
from conftest import NativeRecorder
from oxigram import enums
from oxigram.types import (
    AcceptedGiftTypes,
    PrivacyRuleAllowChats,
    PrivacyRuleAllowContacts,
    PrivacyRuleAllowUsers,
    PrivacyRuleDisallowAll,
    PrivacyRuleDisallowChats,
    PrivacyRuleDisallowUsers,
)
from test_message_effects import run

RULES = [
    {"type": "allow_users", "user_ids": [5]},
    {"type": "allow_contacts"},
    {"type": "disallow_chats", "chat_ids": [-1001234567890]},
    {"type": "disallow_all"},
]

SETTINGS = {
    "v": 1,
    "archive_and_mute_new_chats_from_unknown_users": True,
    "keep_unmuted_chats_archived": False,
    "keep_chats_from_folders_archived": False,
    "hide_read_marks": True,
    "new_chats_require_premium": False,
    "incoming_paid_message_star_count": 50,
    "show_gift_button": True,
    "accepted_gift_types": {
        "unlimited_gifts": True,
        "limited_gifts": True,
        "unique_gifts": False,
        "premium_subscription": True,
        "gifts_from_channels": False,
    },
}


def _client():
    app = oxigram.Client("t_privacy", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(
        {
            "get_privacy": RULES,
            "set_privacy": RULES,
            "get_global_privacy_settings": SETTINGS,
            "set_global_privacy_settings": SETTINGS,
        }
    )
    object.__setattr__(app, "_client", native)
    return app, native


def test_get_privacy():
    app, native = _client()
    rules = run(app.get_privacy(enums.PrivacyKey.PHONE_NUMBER))
    assert native.last("get_privacy").args == {"key": "phone_number"}
    assert [type(rule) for rule in rules] == [
        PrivacyRuleAllowUsers,
        PrivacyRuleAllowContacts,
        PrivacyRuleDisallowChats,
        PrivacyRuleDisallowAll,
    ]
    assert rules[0].user_ids == [5]
    assert rules[2].chat_ids == [-1001234567890]
    assert rules[2].type == "disallow_chats"


def test_set_privacy():
    app, native = _client()
    run(
        app.set_privacy(
            enums.PrivacyKey.STATUS_TIMESTAMP,
            [
                PrivacyRuleAllowUsers(user_ids=[5]),
                PrivacyRuleDisallowUsers(user_ids=[6]),
                PrivacyRuleAllowChats(chat_ids=[-12]),
                PrivacyRuleAllowContacts(),
                PrivacyRuleDisallowAll(),
            ],
        )
    )
    assert native.last("set_privacy").args == {
        "key": "status_timestamp",
        "rules": [
            {"type": "allow_users", "user_ids": [5]},
            {"type": "disallow_users", "user_ids": [6]},
            {"type": "allow_chats", "chat_ids": [-12]},
            {"type": "allow_contacts"},
            {"type": "disallow_all"},
        ],
    }
    run(app.set_privacy(enums.PrivacyKey.BIRTHDAY, PrivacyRuleAllowContacts()))
    assert native.last("set_privacy")["rules"] == [{"type": "allow_contacts"}]


def test_global_privacy_settings():
    app, native = _client()
    settings = run(app.get_global_privacy_settings())
    assert settings.archive_and_mute_new_chats_from_unknown_users is True
    assert settings.hide_read_marks is True
    assert settings.incoming_paid_message_star_count == 50
    assert settings.accepted_gift_types.unique_gifts is False

    run(app.set_global_privacy_settings(hide_read_marks=False, incoming_paid_message_star_count=0))
    assert native.last("set_global_privacy_settings")["settings"] == {
        "hide_read_marks": False,
        "incoming_paid_message_star_count": 0,
    }
    gifts = AcceptedGiftTypes(
        unlimited_gifts=True,
        limited_gifts=False,
        unique_gifts=True,
        premium_subscription=False,
        gifts_from_channels=False,
    )
    run(app.set_global_privacy_settings(accepted_gift_types=gifts))
    assert native.last("set_global_privacy_settings")["settings"] == {
        "accepted_gift_types": {
            "unlimited_gifts": True,
            "limited_gifts": False,
            "unique_gifts": True,
            "premium_subscription": False,
            "gifts_from_channels": False,
        }
    }
