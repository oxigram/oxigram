"""Member and administrator rights past Pyrogram 2.0.106: media kinds one
by one and forum topics in ``ChatPermissions``, topics and stories in
``ChatPrivileges``. Code written for Pyrogram sends what it did."""

from __future__ import annotations

import asyncio
import inspect
import json

import oxigram
import pyrogram
from conftest import NativeRecorder
from oxigram.types import ChatPermissions, ChatPrivileges

PYROGRAM_PERMISSIONS = {
    "can_send_messages",
    "can_send_media_messages",
    "can_send_other_messages",
    "can_send_polls",
    "can_add_web_page_previews",
    "can_change_info",
    "can_invite_users",
    "can_pin_messages",
}


def run(value):
    """Await a coroutine; outside a loop the call already ran synchronously."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client(cls=oxigram.Client):
    app = cls("t_rights", api_id=1, api_hash="h", workers=1)
    chat = json.dumps({"v": 1, "id": -1007, "type": "supergroup", "title": "T"})
    native = NativeRecorder(default=chat)
    object.__setattr__(app, "_client", native)
    return app, native


def test_pyrogram_permissions_travel_as_they_did():
    app, native = _client(pyrogram.Client)
    run(app.set_chat_permissions(-1007, pyrogram.types.ChatPermissions(can_send_messages=True)))
    sent = json.loads(native.last("set_chat_permissions")["permissions_json"])
    assert set(sent) == PYROGRAM_PERMISSIONS


def test_media_kinds_travel_when_given():
    app, native = _client()
    permissions = ChatPermissions(
        can_send_messages=True, can_send_photos=True, can_manage_topics=False
    )
    run(app.set_chat_permissions(-1007, permissions))
    sent = json.loads(native.last("set_chat_permissions")["permissions_json"])
    assert sent["can_send_photos"] is True
    assert sent["can_manage_topics"] is False
    assert "can_send_videos" not in sent  # left out: follows media messages


def test_received_permissions_carry_the_media_kinds():
    permissions = ChatPermissions._from_dict(
        {"can_send_messages": True, "can_send_photos": True, "can_manage_topics": False}
    )
    assert permissions is not None
    assert permissions.can_send_photos is True
    assert permissions.can_manage_topics is False
    assert permissions.can_send_media_messages is False


def test_privileges_carry_topics_and_stories():
    privileges = ChatPrivileges(can_post_stories=True, can_manage_topics=True)
    rights = privileges._to_dict()
    assert rights["can_post_stories"] is True
    assert rights["can_manage_topics"] is True
    assert rights["can_edit_stories"] is False
    received = ChatPrivileges._from_dict({"can_delete_stories": True})
    assert received is not None and received.can_delete_stories is True
