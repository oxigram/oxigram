"""Forwarding, copying, albums and read receipts against a mock native
client, and the Message bound methods built on them."""

from __future__ import annotations

import asyncio
import json

import pytest
from conftest import NativeRecorder
from oxigram import Client, enums, types


def _client(**replies) -> tuple[Client, NativeRecorder]:
    app = Client("t_messages", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(coro):
    return asyncio.run(coro)


def _message(message_id=1, chat_id=-1001, chat_type="supergroup", **fields):
    data = {
        "v": 1,
        "id": message_id,
        "date": 1,
        "chat": {"v": 1, "id": chat_id, "type": chat_type, "title": "G", "username": None},
        **fields,
    }
    return data


def test_forward_messages_returns_one_message_or_a_list():
    app, native = _client(
        forward_messages=json.dumps([_message(10, text="a"), _message(11, text="b")])
    )
    forwarded = run(app.forward_messages(-1001, 42, [3, 4], disable_notification=True))
    assert [m.id for m in forwarded] == [10, 11]
    assert native.last("forward_messages").args == {
        "chat_id": -1001,
        "from_chat_id": 42,
        "message_ids": [3, 4],
        "disable_notification": True,
        "schedule_date": None,
        "protect_content": False,
    }
    one = run(app.forward_messages(-1001, 42, 3))
    assert isinstance(one, types.Message)
    assert one.id == 10
    assert native.last("forward_messages")["message_ids"] == [3]


def test_read_chat_history():
    app, native = _client()
    assert run(app.read_chat_history(-1001)) is True
    assert native.last("read_chat_history").args == {"chat_id": -1001, "max_id": 0}


def _album_reply(params):
    """`get_messages` answer: ids 5..7 form album "g1", the rest are text."""
    return json.dumps(
        [
            _message(i, media_group_id="g1", media="photo", photo={"file_id": f"P{i}"})
            if 5 <= i <= 7
            else _message(i, text="x")
            for i in params["message_ids"]
        ]
    )


def test_get_media_group_fetches_the_ids_around_the_message():
    app, native = _client(get_messages=_album_reply)
    album = run(app.get_media_group(-1001, 6))
    assert [m.id for m in album] == [5, 6, 7]
    assert native.last("get_messages")["message_ids"] == list(range(1, 16))
    with pytest.raises(ValueError, match="media group"):
        run(app.get_media_group(-1001, 9))
    with pytest.raises(ValueError):
        run(app.get_media_group(-1001, 0))


def test_copy_media_group_resends_the_album_by_file_id():
    sent = []

    def send_media_group(params):
        sent.append(params)
        return json.dumps([_message(20), _message(21), _message(22)])

    app, native = _client(get_messages=_album_reply, send_media_group=send_media_group)
    copies = run(app.copy_media_group(99, -1001, 6, captions=["first", "", "third"]))
    assert [m.id for m in copies] == [20, 21, 22]
    call = native.last("send_media_group")
    assert call["chat_id"] == 99
    items = call["items"]
    assert [item[0] for item in items] == ["P5", "P6", "P7"]
    captions = [json.loads(item[2])["caption"] for item in items]
    # an empty caption in the list keeps the item's own (none here)
    assert captions == ["first", "", "third"]


def test_message_copy_resends_text_and_cached_media():
    app, native = _client(send_message=json.dumps(_message(30, text="hi")))
    text = types.Message._from_dict(app, _message(5, text="hi"))
    copied = run(text.copy(77))
    assert copied.id == 30
    call = native.last("send_message")
    assert call["chat_id"] == 77
    assert call["text"] == "hi"

    native.replies["send_cached_media"] = json.dumps(_message(31))
    photo = types.Message._from_dict(
        app, _message(6, media="photo", photo={"file_id": "PH"}, caption="cap")
    )
    run(photo.copy(77, caption="new"))
    call = native.last("send_cached_media")
    assert call["file_id"] == "PH"
    assert call["caption"] == "new"


def test_message_copy_skips_service_messages():
    app, _ = _client()
    service = types.Message._from_dict(app, _message(5, service="pinned_message"))
    assert run(service.copy(77)) is None


def test_copy_message_fetches_then_copies():
    app, native = _client(
        get_messages=json.dumps([_message(5, text="hi")]),
        send_message=json.dumps(_message(30, text="hi")),
    )
    assert run(app.copy_message(77, -1001, 5)).id == 30
    assert native.last("get_messages")["message_ids"] == [5]


def test_message_link_forward_and_react():
    app, native = _client(forward_messages=json.dumps([_message(10)]), send_reaction=True)
    message = types.Message._from_dict(app, _message(5, chat_id=-1001234567890))
    assert message.link == "https://t.me/c/1234567890/5"
    message.chat.username = "public"
    assert message.link == "https://t.me/public/5"
    private = types.Message._from_dict(app, _message(5, chat_id=42, chat_type="private"))
    private.chat.username = "someone"
    assert private.link.startswith("https://t.me/c/")

    assert run(message.forward(99)).id == 10
    assert native.last("forward_messages")["from_chat_id"] == -1001234567890
    assert run(message.react("👍")) is True
    assert native.last("send_reaction")["message_id"] == 5


def test_peer_id_helpers():
    from oxigram import utils

    assert utils.get_channel_id(-1001234567890) == 1234567890
    assert utils.get_channel_id(1234567890) == -1001234567890
    assert utils.get_peer_type(42) == "user"
    assert utils.get_peer_type(-42) == "chat"
    assert utils.get_peer_type(-1001234567890) == "channel"
    with pytest.raises(ValueError):
        utils.get_peer_type(0)
    assert enums.ChatType.PRIVATE
