"""Subscription invite links past Pyrogram 2.0.106: creating and renaming
them, and ``ChatInviteLink.subscription_period``/``subscription_price``."""

from __future__ import annotations

import oxigram
from conftest import NativeRecorder
from oxigram.types import ChatInviteLink
from test_message_effects import run

LINK = {
    "v": 1,
    "invite_link": "https://t.me/+sub",
    "date": 100,
    "is_primary": False,
    "is_revoked": False,
    "name": "Members",
    "subscription_period": 2592000,
    "subscription_price": 50,
}


def _client():
    app = oxigram.Client("t_subscription_links", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=LINK)
    object.__setattr__(app, "_client", native)
    return app, native


def test_create_a_subscription_link():
    app, native = _client()
    link = run(app.create_chat_subscription_invite_link(-1001, 2592000, 50, name="Members"))
    assert isinstance(link, ChatInviteLink)
    assert (link.subscription_period, link.subscription_price) == (2592000, 50)
    assert native.last("create_chat_invite_link").args == {
        "chat_id": -1001,
        "name": "Members",
        "expire_date": None,
        "member_limit": None,
        "creates_join_request": False,
        "subscription_period": 2592000,
        "subscription_price": 50,
    }


def test_edit_a_subscription_link_renames_it_only():
    app, native = _client()
    run(app.edit_chat_subscription_invite_link(-1001, "https://t.me/+sub", name="Fans"))
    assert native.last("edit_chat_invite_link").args == {
        "chat_id": -1001,
        "invite_link": "https://t.me/+sub",
        "name": "Fans",
        "expire_date": None,
        "member_limit": None,
        "creates_join_request": None,
        "revoked": False,
    }


def test_plain_links_have_no_subscription():
    app, native = _client()
    native.default = {"v": 1, "invite_link": "https://t.me/+x"}
    link = run(app.create_chat_invite_link(-1001))
    assert (link.subscription_period, link.subscription_price) == (None, None)
    assert native.last("create_chat_invite_link")["subscription_period"] is None
