"""Test configuration: force the offline fake native for every test."""

from __future__ import annotations

import json
import os
from pathlib import Path

DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)

# Default script: empty (next_update returns None immediately).
DEFAULT_SCRIPT = DATA / "default.jsonl"
if not DEFAULT_SCRIPT.exists():
    DEFAULT_SCRIPT.write_text("", encoding="utf-8")

os.environ["OXIGRAM_FAKE_NATIVE"] = str(DEFAULT_SCRIPT)

import oxigram._fakenative as fakenative  # noqa: E402
import oxigram.bridge as bridge  # noqa: E402


def set_script(envelopes, path=None):
    """Point OXIGRAM_FAKE_NATIVE at a fresh script and reset the bridge."""
    script = Path(path) if path else DEFAULT_SCRIPT
    if path is not None:
        script.parent.mkdir(parents=True, exist_ok=True)
        script.write_text("\n".join(json.dumps(e) for e in envelopes) + "\n", encoding="utf-8")
    os.environ["OXIGRAM_FAKE_NATIVE"] = str(script)
    bridge.reset()
    fakenative.configure(str(script))
    fakenative.reset()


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
