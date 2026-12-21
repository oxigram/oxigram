"""Forum topics: the methods against a mock native client, the topic fields
of messages and chats, and the shims' Pyrogram 2.0.106 view of them."""

from __future__ import annotations

import asyncio
import inspect

import oxigram
import pytest
from conftest import NativeRecorder, envelope
from oxigram import enums, filters
from oxigram.types import ForumTopic, ForumTopicClosed, Message


def _client(cls=oxigram.Client, **replies):
    app = cls("t_forum", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(value):
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def topic_dict(thread_id, name="Ideas", top_id=None, date=1750000000, **extra):
    top = None
    if top_id is not None:
        top = envelope("latest", chat_id=-1007, chat_type="supergroup", message_id=top_id)
        top["message"]["date"] = date
        top = top["message"]
    return {
        "v": 1,
        "message_thread_id": thread_id,
        "name": name,
        "icon_color": 0x6FB9F0,
        "icon_custom_emoji_id": None,
        "date": date,
        "is_general": thread_id == 1,
        "is_closed": False,
        "top_message_id": top_id,
        "top_message": top,
        **extra,
    }


def page(*topics):

    return {"count": len(topics), "topics": list(topics)}


def created_message(message_id=10):
    message = envelope(None, chat_id=-1007, chat_type="supergroup", message_id=message_id)
    message["message"].update(
        service="forum_topic_created",
        forum_topic_created={"name": "Ideas", "icon_color": 7, "icon_custom_emoji_id": 5},
        message_thread_id=message_id,
        is_topic_message=True,
    )
    return message["message"]


def test_create_forum_topic_returns_the_new_topic():

    app, native = _client(create_forum_topic=created_message(10))
    topic = run(app.create_forum_topic(-1007, "Ideas", icon_color=7, icon_custom_emoji_id=5))
    assert native.last("create_forum_topic").args == {
        "chat_id": -1007,
        "name": "Ideas",
        "icon_color": 7,
        "icon_custom_emoji_id": 5,
    }
    assert isinstance(topic, ForumTopic)
    assert (topic.message_thread_id, topic.name, topic.icon_custom_emoji_id) == (10, "Ideas", 5)
    assert topic.creator is not None and topic.creator.id == 222


@pytest.mark.parametrize(
    ("method", "args", "native_args"),
    [
        (
            "edit_forum_topic",
            (-1007, 10, "New"),
            {"topic_id": 10, "name": "New", "icon_custom_emoji_id": None, "closed": None},
        ),
        ("close_forum_topic", (-1007, 10), {"topic_id": 10, "closed": True, "name": None}),
        ("reopen_forum_topic", (-1007, 10), {"topic_id": 10, "closed": False}),
        ("hide_general_forum_topic", (-1007,), {"topic_id": 1, "hidden": True}),
        ("unhide_general_forum_topic", (-1007,), {"topic_id": 1, "hidden": False}),
    ],
)
def test_topic_edits_map_onto_one_native_call(method, args, native_args):
    app, native = _client()
    assert run(getattr(app, method)(*args)) is True
    call = native.last("edit_forum_topic")
    assert call["chat_id"] == -1007
    for key, value in native_args.items():
        assert call[key] == value


def test_delete_forum_topic():
    app, native = _client()
    assert run(app.delete_forum_topic(-1007, 10)) is True
    assert native.last("delete_forum_topic").args == {"chat_id": -1007, "topic_id": 10}


def test_unpin_all_chat_messages_in_one_topic_or_the_whole_chat():
    app, native = _client()
    assert run(app.unpin_all_chat_messages(-1007, message_thread_id=10)) is True
    assert native.last("unpin_all_chat_messages").args == {
        "chat_id": -1007,
        "message_thread_id": 10,
    }
    assert run(app.unpin_all_chat_messages(-1007)) is True
    assert native.last("unpin_all_chat_messages")["message_thread_id"] is None


def test_get_forum_topic_icon_stickers_returns_the_set_stickers():
    sticker = {
        "file_id": "S",
        "file_unique_id": "U",
        "emoji": "⭐",
        "custom_emoji_id": 5,
        "set_name": "Topics",
    }
    icon_set = {"name": "Topics", "title": "Topic icons", "stickers": [sticker]}
    app, native = _client(get_forum_topic_icon_stickers=icon_set)
    (icon,) = run(app.get_forum_topic_icon_stickers())
    assert (icon.custom_emoji_id, icon.emoji, icon.set_name) == (5, "⭐", "Topics")
    assert native.last("get_forum_topic_icon_stickers").args == {}


def test_get_forum_topics_pages_after_the_last_topic():
    pages = [
        page(topic_dict(1, "General", top_id=50, date=300), topic_dict(4, top_id=40, date=200)),
        # the pinned General topic leads the next page again
        page(topic_dict(1, "General", top_id=50, date=300), topic_dict(9, top_id=30, date=100)),
        page(topic_dict(1, "General", top_id=50, date=300)),
    ]
    app, native = _client(get_forum_topics=lambda params: pages.pop(0))

    async def collect():
        return [topic async for topic in app.get_forum_topics(-1007)]

    topics = asyncio.run(collect())
    assert [topic.message_thread_id for topic in topics] == [1, 4, 9]
    assert topics[0].is_general and topics[0].top_message.text == "latest"
    calls = [call for call in native.calls if call.name == "get_forum_topics"]
    assert [(c["offset_date"], c["offset_id"], c["offset_topic"]) for c in calls] == [
        (0, 0, 0),
        (200, 40, 4),
        (100, 30, 9),
    ]


def test_get_forum_topics_honors_limit():
    app, native = _client(get_forum_topics=page(topic_dict(1), topic_dict(4), topic_dict(9)))

    async def collect():
        return [topic async for topic in app.get_forum_topics(-1007, limit=2, query="id")]

    assert [topic.message_thread_id for topic in asyncio.run(collect())] == [1, 4]
    assert native.last("get_forum_topics")["query"] == "id"
    assert native.last("get_forum_topics")["limit"] == 2


def test_get_forum_topics_by_id_single_and_many():
    app, native = _client(
        get_forum_topics_by_id=page(
            topic_dict(4), {"v": 1, "message_thread_id": 6, "is_deleted": True}
        )
    )
    topics = run(app.get_forum_topics_by_id(-1007, [4, 6]))
    assert native.last("get_forum_topics_by_id")["topic_ids"] == [4, 6]
    assert [topic.is_deleted for topic in topics] == [None, True]
    single = run(app.get_forum_topics_by_id(-1007, 4))
    assert isinstance(single, ForumTopic) and native.last("get_forum_topics_by_id")[
        "topic_ids"
    ] == [4]


def test_messages_carry_topic_fields():
    app, _ = _client()
    message = Message._from_dict(app, created_message(10))
    assert message.service is enums.MessageServiceType.FORUM_TOPIC_CREATED
    assert message.forum_topic_created is not None
    assert message.forum_topic_created.name == "Ideas"
    assert (message.message_thread_id, message.is_topic_message) == (10, True)

    closed = envelope(None, chat_type="supergroup")["message"]
    closed.update(service="forum_topic_closed", forum_topic_closed={})
    closed_message = Message._from_dict(app, closed)
    assert isinstance(closed_message.forum_topic_closed, ForumTopicClosed)
    assert asyncio.run(filters.forum_topic_closed(app, closed_message))
    assert not asyncio.run(filters.forum_topic_created(app, closed_message))


def test_chats_mark_forums():
    data = envelope("hi", chat_id=-1007, chat_type="supergroup")["message"]
    data["chat"]["is_forum"] = True
    assert Message._from_dict(None, data).chat.is_forum is True
    assert Message._from_dict(None, envelope("hi")["message"]).chat.is_forum is None


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_shim_clients_see_topic_service_messages_as_pyrogram_did(shim):
    """Pyrogram 2.0.106 had no topic service kinds: its `service` stays
    None, so `filters.service` does not match them."""
    import importlib

    module = importlib.import_module(shim)
    app, _ = _client(module.Client)
    message = Message._from_dict(app, created_message(10))
    assert message.service is None
    assert not asyncio.run(module.filters.service(app, message))
    assert not hasattr(module.filters, "forum_topic_created")

    # kinds Pyrogram knew are untouched
    pinned = envelope(None, chat_type="supergroup")["message"]
    pinned.update(service="pinned_message")
    assert Message._from_dict(app, pinned).service is enums.MessageServiceType.PINNED_MESSAGE
