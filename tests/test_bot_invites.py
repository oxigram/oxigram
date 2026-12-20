"""Bot owners inviting users to the private chat with the bot (Bot API
10.5): Client.invite_users_to_bot and WriteAccessAllowed.inviter."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import NativeRecorder
from oxigram import filters
from oxigram.enums import MessageServiceType
from oxigram.types import User
from test_chat_events import message
from test_message_effects import run

INVITE = {"inviter": {"v": 1, "id": 3, "first_name": "Owner"}}


def test_invite_users_to_bot_resolves_every_user():
    app = oxigram.Client("t_bot_invites", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"invite_users_to_bot": True})
    object.__setattr__(app, "_client", native)
    assert run(app.invite_users_to_bot(7, [8, 9])) is True
    assert native.last("invite_users_to_bot").args == {"bot_id": 7, "user_ids": [8, 9]}
    run(app.invite_users_to_bot(7, 8))
    assert native.last("invite_users_to_bot").args == {"bot_id": 7, "user_ids": [8]}


def test_write_access_allowed_carries_the_inviter():
    app, msg = message(service="write_access_allowed", write_access_allowed=INVITE)
    assert msg.service is MessageServiceType.WRITE_ACCESS_ALLOWED
    allowed = msg.write_access_allowed
    assert isinstance(allowed.inviter, User) and allowed.inviter.id == 3
    assert allowed.inviter._client is app
    assert allowed.from_request is None and allowed.web_app_name is None
    assert asyncio.run(filters.write_access_allowed(app, msg))


def test_the_shims_see_no_bot_invite():
    _, msg = message(pyrogram.Client, service="write_access_allowed", write_access_allowed=INVITE)
    # as for every service kind past Pyrogram 2.0.106, only the kind is hidden
    assert msg.service is None
