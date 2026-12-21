"""Reply targets past Pyrogram 2.0.106: forum topics, replies to other
chats and quotes, and how the shims' clients keep Pyrogram's replies."""

from __future__ import annotations

import asyncio
import inspect

import oxigram
import pytest
from conftest import NativeRecorder, envelope
from oxigram import enums
from oxigram.types import Message, MessageEntity, ReplyParameters

SENT = envelope("ok", chat_id=-1007, chat_type="supergroup", message_id=50)["message"]


def run(value):
    """Await a coroutine; outside a loop the call already ran synchronously."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client(cls=oxigram.Client, **replies):
    app = cls("t_replies", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"send_message": SENT, **replies})
    object.__setattr__(app, "_client", native)
    return app, native


def reply_to(native, method="send_message"):
    options = native.last(method)["send_options"]
    return options["reply_to"] if options is not None else None


def test_plain_sends_carry_no_reply():
    app, native = _client()
    run(app.send_message(-1007, "hi"))
    assert reply_to(native) is None


def test_message_thread_id_posts_in_a_topic():
    app, native = _client()
    run(app.send_message(-1007, "hi", message_thread_id=10))
    assert reply_to(native) == {"message_id": None, "message_thread_id": 10}
    run(app.send_message(-1007, "hi", reply_to_message_id=12, message_thread_id=10))
    assert reply_to(native) == {"message_id": 12, "message_thread_id": 10}


def test_reply_parameters_reply_to_other_chats_with_a_quote():
    app, native = _client()
    params = ReplyParameters(
        message_id=7,
        chat_id=-1009,
        quote="**bold** part",
        quote_parse_mode=enums.ParseMode.MARKDOWN,
        quote_position=4,
    )
    run(app.send_message(-1007, "hi", reply_parameters=params))
    sent = reply_to(native)
    assert (sent["message_id"], sent["chat_id"], sent["quote"]) == (7, -1009, "bold part")
    assert sent["quote_entities"] == [{"type": "bold", "offset": 0, "length": 4}]
    assert sent["quote_position"] == 4


def test_reply_parameters_quote_is_plain_text_by_default():
    app, native = _client()
    quote_entities = [MessageEntity(type=enums.MessageEntityType.ITALIC, offset=0, length=2)]
    params = ReplyParameters(message_id=7, quote="**x**", quote_entities=None)
    run(app.send_message(-1007, "hi", reply_parameters=params))
    assert reply_to(native)["quote"] == "**x**"
    assert reply_to(native)["quote_entities"] is None

    params = ReplyParameters(message_id=7, quote="ab", quote_entities=quote_entities)
    run(app.send_message(-1007, "hi", reply_parameters=params))
    assert reply_to(native)["quote_entities"][0]["type"] == "italic"


def test_reply_to_message_id_and_reply_parameters_exclude_each_other():
    app, _ = _client()
    with pytest.raises(ValueError):
        run(
            app.send_message(
                -1007, "hi", reply_to_message_id=3, reply_parameters=ReplyParameters(3)
            )
        )


def test_media_senders_take_the_thread_too():
    photo = envelope(None, chat_id=-1007, chat_type="supergroup", message_id=51)["message"]
    app, native = _client(send_photo=photo)
    run(app.send_photo(-1007, b"\x89PNG", message_thread_id=10))
    assert reply_to(native, "send_photo") == {"message_id": None, "message_thread_id": 10}


def topic_message(message_id=20, thread=10):
    data = envelope("in a topic", chat_id=-1007, chat_type="supergroup", message_id=message_id)
    data["message"].update(
        reply_to_message_id=thread, message_thread_id=thread, is_topic_message=True
    )
    return data["message"]


def test_bound_replies_stay_in_the_topic():
    app, native = _client()
    message = Message._from_dict(app, topic_message())
    run(message.reply_text("answer", quote=False))
    assert reply_to(native) == {"message_id": None, "message_thread_id": 10}


def test_bound_replies_take_another_topic():
    app, native = _client()
    message = Message._from_dict(app, topic_message())
    run(message.reply_text("answer", quote=False, message_thread_id=9))
    assert reply_to(native) == {"message_id": None, "message_thread_id": 9}


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_shim_bound_replies_keep_pyrogram_behavior(shim):
    """Pyrogram's unquoted reply to a topic message names no topic (and
    lands in the General topic): the shims keep that."""
    import importlib

    app, native = _client(importlib.import_module(shim).Client)
    message = Message._from_dict(app, topic_message())
    run(message.reply_text("answer", quote=False))
    assert reply_to(native) is None


def test_received_replies_carry_their_quote():
    data = envelope("reply")["message"]
    data["quote"] = {
        "text": "quoted",
        "entities": [{"type": "bold", "offset": 0, "length": 6}],
        "position": 3,
        "is_manual": True,
    }
    quote = Message._from_dict(None, data).quote
    assert quote is not None
    assert (quote.text, quote.position, quote.is_manual) == ("quoted", 3, True)
    assert quote.entities is not None and quote.entities[0].type is enums.MessageEntityType.BOLD
    assert Message._from_dict(None, envelope("plain")["message"]).quote is None


def test_forward_messages_into_a_topic():
    app, native = _client(forward_messages=[SENT])
    run(app.forward_messages(-1007, -1009, 3, message_thread_id=10))
    assert native.last("forward_messages")["message_thread_id"] == 10
