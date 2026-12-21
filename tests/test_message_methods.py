"""Forwarding, copying, albums and read receipts against a mock native
client, and the Message bound methods built on them."""

from __future__ import annotations

import asyncio
import inspect

import pytest
from conftest import NativeRecorder
from oxigram import Client, enums, types


def _client(**replies) -> tuple[Client, NativeRecorder]:
    app = Client("t_messages", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(value):
    """Await a coroutine; a method called outside a loop already ran
    synchronously (see `oxigram.sync`) and is its own result."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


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
    app, native = _client(forward_messages=[_message(10, text="a"), _message(11, text="b")])
    forwarded = run(app.forward_messages(-1001, 42, [3, 4], disable_notification=True))
    assert [m.id for m in forwarded] == [10, 11]
    assert native.last("forward_messages").args == {
        "chat_id": -1001,
        "from_chat_id": 42,
        "message_ids": [3, 4],
        "disable_notification": True,
        "schedule_date": None,
        "protect_content": False,
        "message_thread_id": None,
        "send_options": None,
        "video_start_timestamp": None,
        "drop_author": False,
        "drop_media_captions": False,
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
    return [
        _message(i, media_group_id="g1", media="photo", photo={"file_id": f"P{i}"})
        if 5 <= i <= 7
        else _message(i, text="x")
        for i in params["message_ids"]
    ]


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
        return [_message(20), _message(21), _message(22)]

    app, native = _client(get_messages=_album_reply, send_media_group=send_media_group)
    copies = run(app.copy_media_group(99, -1001, 6, captions=["first", "", "third"]))
    assert [m.id for m in copies] == [20, 21, 22]
    call = native.last("send_media_group")
    assert call["chat_id"] == 99
    items = call["items"]
    assert [item[0] for item in items] == ["P5", "P6", "P7"]
    captions = [item[2]["caption"] for item in items]
    # an empty caption in the list keeps the item's own (none here)
    assert captions == ["first", "", "third"]


def test_message_copy_resends_text_and_cached_media():
    app, native = _client(send_message=_message(30, text="hi"))
    text = types.Message._from_dict(app, _message(5, text="hi"))
    copied = run(text.copy(77))
    assert copied.id == 30
    call = native.last("send_message")
    assert call["chat_id"] == 77
    assert call["text"] == "hi"

    native.replies["send_cached_media"] = _message(31)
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
        get_messages=[_message(5, text="hi")],
        send_message=_message(30, text="hi"),
    )
    assert run(app.copy_message(77, -1001, 5)).id == 30
    assert native.last("get_messages")["message_ids"] == [5]


def test_message_link_forward_and_react():
    app, native = _client(forward_messages=[_message(10)], send_reaction=True)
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


def _poll_message(message_id=5):
    poll = {
        "id": "777",
        "question": "Q?",
        "options": [
            {"text": "a", "voter_count": 0, "data": "AA"},
            {"text": "b", "voter_count": 0, "data": "AQ"},
        ],
        "type": "regular",
    }
    return _message(message_id, media="poll", poll=poll)


def _poll_json(chosen=None):
    return {
        "v": 1,
        "id": "777",
        "question": "Q?",
        "options": [{"text": "a", "voter_count": 1, "data": "AA"}],
        "total_voter_count": 1,
        "chosen_option_id": chosen,
        "type": "regular",
    }


def test_vote_poll_sends_the_option_data():
    app, native = _client(get_messages=[_poll_message()], send_vote=_poll_json(chosen=1))
    poll = run(app.vote_poll(-1001, 5, 1))
    assert poll.chosen_option_id == 1
    assert native.last("send_vote").args == {
        "chat_id": -1001,
        "message_id": 5,
        "options": [b"\x01"],
    }
    run(app.vote_poll(-1001, 5, [0, 1]))
    assert native.last("send_vote")["options"] == [b"\x00", b"\x01"]


def test_retract_vote_refetches_when_the_reply_has_no_poll():
    app, native = _client(send_vote=None, get_messages=[_poll_message()])
    poll = run(app.retract_vote(-1001, 5))
    assert poll.id == "777"
    assert native.last("send_vote")["options"] == []


def test_stop_poll_closes_by_poll_id():
    app, native = _client(get_messages=[_poll_message()], stop_poll=_poll_json())
    assert run(app.stop_poll(-1001, 5)).id == "777"
    assert native.last("stop_poll").args == {
        "chat_id": -1001,
        "message_id": 5,
        "poll_id": 777,
        "reply_markup": None,
    }


def test_message_vote_and_retract():
    app, native = _client(get_messages=[_poll_message()], send_vote=_poll_json())
    message = types.Message._from_dict(app, _poll_message())
    run(message.vote(0))
    assert native.last("send_vote")["options"] == [b"\x00"]
    run(message.retract_vote())
    assert native.last("send_vote")["options"] == []


def _pages(pages):
    """A native reply answering each call with the next page."""
    replies = iter(pages)

    def reply(_params):
        messages = next(replies, [])
        return {"count": 42, "messages": messages}

    return reply


def test_search_messages_pages_by_offset_and_honors_limit():
    first = [_message(i, text="x") for i in (9, 8)]
    second = [_message(7, text="x")]
    app, native = _client(search_messages=_pages([first, second]))

    async def collect():
        return [
            m.id
            async for m in app.search_messages(
                -1001, "x", filter=enums.MessagesFilter.PHOTO, from_user=5
            )
        ]

    assert run(collect()) == [9, 8, 7]
    calls = [c for c in native.calls if c.name == "search_messages"]
    assert [c["offset"] for c in calls] == [0, 2, 3]
    assert calls[0].args == {
        "chat_id": -1001,
        "query": "x",
        "filter": "photo",
        "offset": 0,
        "limit": 100,
        "from_user": 5,
    }

    app, native = _client(search_messages=_pages([first, second]))

    async def first_one():
        return [m.id async for m in app.search_messages(-1001, limit=1)]

    assert run(first_one()) == [9]
    assert native.last("search_messages")["limit"] == 1


def test_search_global_continues_after_the_last_message():
    first = [_message(9, chat_id=-1001, text="x"), _message(4, chat_id=-1002, text="x")]
    app, native = _client(search_global=_pages([first, []]))

    async def collect():
        return [m.id async for m in app.search_global("x")]

    assert run(collect()) == [9, 4]
    calls = [c for c in native.calls if c.name == "search_global"]
    assert calls[0].args == {
        "query": "x",
        "filter": "empty",
        "offset_date": 0,
        "offset_chat_id": None,
        "offset_id": 0,
        "limit": 100,
    }
    assert calls[1]["offset_chat_id"] == -1002
    assert calls[1]["offset_id"] == 4
    assert calls[1]["offset_date"] == 1


def test_search_counts():
    app, native = _client(search_messages=_pages([[]]), search_global=_pages([[]]))
    assert run(app.search_messages_count(-1001, "x")) == 42
    assert native.last("search_messages")["limit"] == 1
    assert run(app.search_global_count("x", enums.MessagesFilter.URL)) == 42
    assert native.last("search_global")["filter"] == "url"


def test_discussion_message_and_replies():
    app, native = _client(
        get_discussion_message=_message(50, chat_id=-1002, text="post"),
        get_discussion_replies=_pages([[_message(61, text="c1"), _message(60, text="c0")]]),
    )
    assert run(app.get_discussion_message(-1001, 7)).id == 50
    assert native.last("get_discussion_message").args == {"chat_id": -1001, "message_id": 7}

    async def collect():
        return [m.id async for m in app.get_discussion_replies(-1001, 7)]

    assert run(collect()) == [61, 60]
    calls = [c for c in native.calls if c.name == "get_discussion_replies"]
    assert [c["offset"] for c in calls] == [0, 2]

    native.replies["get_discussion_replies"] = _pages([[]])
    assert run(app.get_discussion_replies_count(-1001, 7)) == 42
    assert native.last("get_discussion_replies")["limit"] == 1


def test_get_custom_emoji_stickers():
    sticker = {
        "file_id": "S",
        "file_unique_id": "U",
        "width": 100,
        "height": 100,
        "emoji": "🙂",
        "custom_emoji_id": 5,
    }
    app, native = _client(get_custom_emoji_stickers=[sticker])
    stickers = run(app.get_custom_emoji_stickers([5, 6]))
    assert isinstance(stickers[0], types.Sticker)
    assert stickers[0].emoji == "🙂"
    assert stickers[0].custom_emoji_id == 5
    assert native.last("get_custom_emoji_stickers").args == {"custom_emoji_ids": [5, 6]}


INLINE_ID = "AgAAABXNWwcAAAAA1v________8"


def test_edit_inline_text_caption_and_markup():
    from oxigram.types import InlineKeyboardButton, InlineKeyboardMarkup

    app, native = _client(edit_inline_message=True)
    assert run(app.edit_inline_text(INLINE_ID, "**hi**", disable_web_page_preview=True)) is True
    call = native.last("edit_inline_message")
    assert call["inline_message_id"] == INLINE_ID
    assert call["text"] == "hi"
    assert call["entities"][0]["type"] == "bold"
    assert call["link_preview"] is False
    assert call["media"] is None

    run(app.edit_inline_caption(INLINE_ID, "cap"))
    assert native.last("edit_inline_message")["text"] == "cap"

    markup = InlineKeyboardMarkup([[InlineKeyboardButton("a", callback_data="a")]])
    run(app.edit_inline_reply_markup(INLINE_ID, markup))
    call = native.last("edit_inline_message")
    assert call["text"] is None
    assert call["reply_markup"] is not None


def test_edit_inline_media_sends_the_descriptor():
    app, native = _client(edit_inline_message=True)
    media = types.InputMediaPhoto("AgACAgIAAx0", caption=None)
    assert run(app.edit_inline_media(INLINE_ID, media)) is True
    call = native.last("edit_inline_message")
    assert call["media"] == "AgACAgIAAx0"
    assert call["media_meta"]["kind"] == "photo"
    assert call["text"] is None

    assert call["cover"] is None


def test_edit_inline_media_sends_the_video_cover():
    app, native = _client(edit_inline_message=True)
    media = types.InputMediaVideo("BAACAgIAAx0", cover="AgACAgIAAx0")
    assert run(app.edit_inline_media(INLINE_ID, media)) is True
    call = native.last("edit_inline_message")
    assert call["media_meta"]["kind"] == "video"
    assert call["cover"] == "AgACAgIAAx0"


def test_edit_inline_media_sends_a_live_photo_still_and_video():
    app, native = _client(edit_inline_message=True)
    media = types.InputMediaLivePhoto("BAACAgIAAx0", photo="AgACAgIAAx0")
    assert run(app.edit_inline_media(INLINE_ID, media)) is True
    call = native.last("edit_inline_message")
    assert call["media_meta"]["kind"] == "live_photo"
    assert call["media"] == "AgACAgIAAx0"
    assert call["live_video"] == "BAACAgIAAx0"


def test_callback_query_edits_inline_messages_inline():
    from oxigram.types import CallbackQuery

    app, native = _client(edit_inline_message=True)
    query = CallbackQuery._from_dict(
        app,
        {
            "id": "1",
            "from_user": {"id": 5, "first_name": "A"},
            "chat_instance": "9",
            "inline_message_id": INLINE_ID,
            "data": "x",
        },
    )
    assert run(query.edit_message_text("new")) is True
    assert native.last("edit_inline_message")["text"] == "new"
    assert run(query.edit_message_reply_markup(None)) is True


def test_stream_media_yields_mebibyte_chunks_from_two_parts():
    part = 512 * 1024
    file = bytes(range(256)) * (part * 5 // 256) + b"tail"  # 2.5 MiB + 4 bytes

    def chunk(params):
        start = params["chunk_offset"] * params["chunk_size"]
        return file[start : start + params["chunk_size"]]

    app, _ = _client(download_chunk=chunk)

    async def collect(target, **kwargs):
        return [c async for c in app.stream_media(target, **kwargs)]

    chunks = run(collect("FILEID"))
    assert [len(c) for c in chunks] == [2 * part, 2 * part, part + 4]
    assert b"".join(chunks) == file

    assert run(collect("FILEID", limit=1, offset=1)) == [file[2 * part : 4 * part]]

    message = types.Message._from_dict(
        app,
        _message(5, media="document", document={"file_id": "FILEID", "file_size": len(file)}),
    )
    assert run(collect(message, offset=-1)) == [file[4 * part :]]
    with pytest.raises(ValueError, match="Negative offsets"):
        run(collect("FILEID", offset=-1))


def test_sticker_set_names_are_looked_up_once_and_cached():
    from oxigram import errors

    types.Sticker._set_names.clear()
    app, native = _client(get_sticker_set_name="Cats")

    def sticker_message(set_ref):
        return {
            "v": 1,
            "id": 3,
            "chat": {"v": 1, "id": 5, "type": "private"},
            "media": "sticker",
            "sticker": {"file_id": "F", "file_unique_id": "U", "emoji": "😺", **set_ref},
        }

    first = run(types.Message._parse(app, sticker_message({"set_id": [10, 20]})))
    second = run(types.Message._parse(app, sticker_message({"set_id": [10, 20]})))
    assert (first.sticker.set_name, second.sticker.set_name) == ("Cats", "Cats")
    assert [c.name for c in native.calls].count("get_sticker_set_name") == 1
    assert native.last("get_sticker_set_name").args == {"set_id": 10, "access_hash": 20}

    named = run(types.Message._parse(app, sticker_message({"set_name": "Dogs"})))
    assert named.sticker.set_name == "Dogs"
    assert [c.name for c in native.calls].count("get_sticker_set_name") == 1

    def gone(_params):
        raise errors.StickersetInvalid()

    native.replies["get_sticker_set_name"] = gone
    orphan = run(types.Message._parse(app, sticker_message({"set_id": [11, 0]})))
    assert orphan.sticker.set_name is None
