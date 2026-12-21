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


def _service_reply(app, service, **fields):
    """A service message replying to message 3, whose copy is cached."""
    target = Message._from_dict(app, envelope("game", chat_id=-1007, message_id=3)["message"])
    app.message_cache[(-1007, 3)] = target
    data = envelope(None, chat_id=-1007, chat_type="supergroup", message_id=9)["message"]
    data.update(service=service, reply_to_message_id=3, service_message=True, **fields)
    return asyncio.run(Message._parse(app, data)), target


@pytest.mark.parametrize("service", ["pinned_message", "game_high_score"])
def test_service_messages_keep_their_reply_id(service):
    app = _app(oxigram.Client)
    message, _ = _service_reply(app, service, game_high_score=10)
    assert message.reply_to_message_id == 3
    assert asyncio.run(oxigram.filters.reply(app, message))


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_shim_clients_see_no_reply_id_on_service_messages(shim):
    module = importlib.import_module(shim)
    app = _app(module.Client)
    pin, target = _service_reply(app, "pinned_message")
    assert pin.reply_to_message_id is None
    assert not asyncio.run(module.filters.reply(app, pin))
    assert pin.pinned_message is target

    # as in Pyrogram, a game score's reply is the game message
    score, target = _service_reply(app, "game_high_score", game_high_score=10)
    assert score.reply_to_message_id is None
    assert not asyncio.run(module.filters.reply(app, score))
    assert score.reply_to_message is target

    # regular replies are untouched
    data = envelope("hi", chat_id=-1007, chat_type="supergroup")["message"]
    data["reply_to_message_id"] = 3
    reply = Message._from_dict(app, data)
    assert reply.reply_to_message_id == 3


def _album_item(app):
    data = envelope("pic", media_group_id="13579246801357924")["message"]
    return Message._from_dict(app, data)


def test_album_ids_are_strings():
    assert _album_item(_app(oxigram.Client)).media_group_id == "13579246801357924"


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_shim_clients_get_album_ids_as_ints(shim):
    module = importlib.import_module(shim)
    app = _app(module.Client)
    assert _album_item(app).media_group_id == 13579246801357924
    assert asyncio.run(module.filters.media_group(app, _album_item(app)))
