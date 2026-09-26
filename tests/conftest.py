"""Shared helpers for the unit tests.

The unit tests exercise the pure-Python compat logic (dispatcher, filters,
types, shims) with hand-built schema envelopes. Everything that needs
MTProto runs against Telegram's own servers in ``test_live_telegram.py``.
"""

from __future__ import annotations


def envelope(
    text,
    chat_id=111,
    chat_type="private",
    message_id=1,
    sender_id=222,
    update_type="new_message",
    **overrides,
):
    """Build a schema envelope the way the native core would emit one."""
    message = {
        "v": 1,
        "id": message_id,
        "text": text,
        "caption": None,
        "date": 1750000000,
        "outgoing": False,
        "service": False,
        "chat": {
            "v": 1,
            "id": chat_id,
            "type": chat_type,
            "title": "Test Chat" if chat_type not in ("private", "bot") else None,
            "username": "test_chat",
            "first_name": "Alice" if chat_type in ("private", "bot") else None,
            "last_name": None,
        },
        "from_user": {
            "v": 1,
            "id": sender_id,
            "is_bot": False,
            "is_self": False,
            "first_name": "Alice",
            "last_name": None,
            "username": "alice",
        },
        "sender_chat": None,
        "reply_to_message_id": None,
        "media": False,
    }
    message.update(overrides)
    return {"v": 1, "type": update_type, "message": message}
