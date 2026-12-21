"""Message fields the shims keep as Pyrogram 2.0.106 had them, where
oxigram's own clients see more."""

from __future__ import annotations

import asyncio
import importlib

import oxigram
import pytest
from conftest import envelope
from oxigram import enums
from oxigram.types import Message


def _app(cls):
    return cls("t_legacy_fields", api_id=1, api_hash="h", workers=1)


def _joined_by_request():
    data = envelope(None, chat_id=-1007, chat_type="supergroup")["message"]
    data.update(
        service="new_chat_members",
        new_chat_members=[{"v": 1, "id": 222, "first_name": "Alice"}],
        joined_by_request=True,
    )
    return data


def test_an_approved_join_request_lists_the_new_member():
    app = _app(oxigram.Client)
    message = Message._from_dict(app, _joined_by_request())
    assert message.service is enums.MessageServiceType.NEW_CHAT_MEMBERS
    assert [user.id for user in message.new_chat_members] == [222]
    assert asyncio.run(oxigram.filters.new_chat_members(app, message))


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_shim_clients_see_no_new_member_in_an_approved_join_request(shim):
    module = importlib.import_module(shim)
    app = _app(module.Client)
    message = Message._from_dict(app, _joined_by_request())
    assert message.service is None
    assert message.new_chat_members is None
    assert not asyncio.run(module.filters.new_chat_members(app, message))

    # a join by link still lists the member, as in Pyrogram
    by_link = _joined_by_request()
    del by_link["joined_by_request"]
    joined = Message._from_dict(app, by_link)
    assert joined.service is enums.MessageServiceType.NEW_CHAT_MEMBERS
    assert asyncio.run(module.filters.new_chat_members(app, joined))
