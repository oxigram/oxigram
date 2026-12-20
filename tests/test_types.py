from __future__ import annotations

import asyncio
import inspect
from datetime import datetime
from typing import ClassVar

import pytest
from conftest import NativeCall
from oxigram.enums import ChatType, MessageMediaType, MessageServiceType, ParseMode, PollType
from oxigram.types import Chat, Message, Photo, Poll, PollOption, Thumbnail


def test_message_from_dict_text():
    m = Message._from_dict(
        None,
        {
            "v": 1,
            "id": 42,
            "text": "hello",
            "caption": None,
            "date": 1750000000,
            "outgoing": False,
            "service": None,
            "chat": {
                "v": 1,
                "id": 111,
                "type": "private",
                "title": None,
                "username": "alice",
                "first_name": "Alice",
                "last_name": None,
            },
            "from_user": {
                "v": 1,
                "id": 111,
                "is_bot": False,
                "is_self": False,
                "first_name": "Alice",
                "last_name": None,
                "username": "alice",
            },
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": False,
        },
    )
    assert m.id == 42
    assert m.text == "hello"
    assert m.caption is None
    assert m.media is None
    assert m.incoming is True
    assert m.outgoing is False
    assert m.chat.type == ChatType.PRIVATE
    assert m.from_user.username == "alice"
    assert m.from_user.name == "Alice"
    assert m.date is not None


def test_link_preview_message_stays_a_text():
    import asyncio

    from oxigram import filters
    from oxigram.enums import MessageMediaType

    m = Message._from_dict(
        None,
        {
            "id": 1,
            "text": "see https://example.com",
            "caption": None,
            "date": 0,
            "chat": None,
            "media": "web_page",
            "web_page": {"id": "77", "url": "https://example.com/", "title": "Example"},
            "entities": [{"type": "url", "offset": 4, "length": 19}],
        },
    )
    assert m.text == "see https://example.com"
    assert m.caption is None
    assert m.media is MessageMediaType.WEB_PAGE
    assert m.web_page.title == "Example"
    assert m.entities[0].offset == 4
    assert m.caption_entities is None
    assert asyncio.run(filters.text(None, m))
    assert asyncio.run(filters.web_page(None, m))


def test_service_message():
    m = Message._from_dict(
        None,
        {
            "id": 1,
            "text": None,
            "caption": None,
            "date": 0,
            "outgoing": False,
            "service": "new_chat_title",
            "new_chat_title": "Renamed",
            "chat": None,
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": False,
        },
    )
    assert m.service is MessageServiceType.NEW_CHAT_TITLE
    assert m.new_chat_title == "Renamed"
    assert m.text is None


def test_message_carries_forward_via_and_service_fields():
    import asyncio

    from oxigram import filters

    m = Message._from_dict(
        None,
        {
            "id": 2,
            "text": "fwd",
            "date": 1,
            "chat": {"id": -100, "type": "supergroup"},
            "media": False,
            "mentioned": True,
            "media_group_id": "123",
            "edit_date": 2,
            "views": 7,
            "via_bot": {"id": 9, "is_bot": True, "username": "helper"},
            "forward_from": {"id": 5, "first_name": "Ann"},
            "forward_date": 3,
        },
    )
    assert m.via_bot.username == "helper"
    assert m.forward_from.first_name == "Ann"
    assert m.forward_date is not None and m.edit_date is not None
    for flt in (filters.forwarded, filters.via_bot, filters.mentioned, filters.media_group):
        assert asyncio.run(flt(None, m)), flt

    joined = Message._from_dict(
        None,
        {
            "id": 3,
            "service": "new_chat_members",
            "new_chat_members": [{"id": 5, "first_name": "Ann"}],
            "chat": {"id": -100, "type": "supergroup"},
        },
    )
    assert joined.new_chat_members[0].first_name == "Ann"
    assert asyncio.run(filters.new_chat_members(None, joined))
    assert asyncio.run(filters.service(None, joined))


def test_chat_types():
    assert Chat._from_dict({"id": 1, "type": "bot"}).type == ChatType.BOT
    assert Chat._from_dict({"id": -1, "type": "group"}).type == ChatType.GROUP
    assert Chat._from_dict({"id": -100, "type": "supergroup"}).type == ChatType.SUPERGROUP
    assert Chat._from_dict({"id": -100, "type": "channel"}).type == ChatType.CHANNEL
    assert ChatType.PRIVATE == "private"
    assert ParseMode.MARKDOWN == "markdown"


def test_message_equality():
    a = Message._from_dict(
        None,
        {
            "id": 1,
            "text": "x",
            "date": 0,
            "outgoing": False,
            "chat": {"id": 111, "type": "private"},
        },
    )
    b = Message._from_dict(
        None,
        {
            "id": 1,
            "text": "y",
            "date": 0,
            "outgoing": False,
            "chat": {"id": 111, "type": "private"},
        },
    )
    c = Message._from_dict(
        None,
        {
            "id": 2,
            "text": "x",
            "date": 0,
            "outgoing": False,
            "chat": {"id": 111, "type": "private"},
        },
    )
    assert a == b
    assert a != c


class RecordingClient:
    """Stands in for ``oxigram.Client`` under the bound methods
    (``Message.reply_*`` and friends): every call is bound against the real
    ``Client`` method's signature, so a misspelled keyword or a wrong arity
    fails the test. ``calls`` records each as a ``NativeCall`` (name plus
    every parameter by name, defaults applied)."""

    _REPLIES: ClassVar[dict] = {"delete_messages": 1}

    def __init__(self):
        self.calls: list[NativeCall] = []

    def __getattr__(self, name: str):
        from oxigram import Client

        method = getattr(Client, name, None) if not name.startswith("_") else None
        if not callable(method):
            raise AttributeError(name)
        signature = inspect.signature(method)

        async def call(*args, **kwargs):
            bound = signature.bind(None, *args, **kwargs)
            bound.apply_defaults()
            params = dict(bound.arguments)
            params.pop("self")
            self.calls.append(NativeCall(name, params))
            return self._REPLIES.get(name)

        return call


def _msg(client, chat_type="private"):
    return Message._from_dict(
        client,
        {
            "id": 7,
            "text": "hi",
            "caption": None,
            "date": 0,
            "outgoing": False,
            "service": None,
            "chat": {
                "v": 1,
                "id": 111,
                "type": chat_type,
                "title": "Group" if chat_type != "private" else None,
                "username": None,
                "first_name": "Alice" if chat_type == "private" else None,
                "last_name": None,
            },
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": False,
        },
    )


def test_reply_text_quote_defaults():
    client = RecordingClient()

    # private chat: quote defaults to False
    _msg(client).reply_text("pong")
    assert client.calls[-1]["reply_to_message_id"] is None

    # group: quote defaults to True
    _msg(client, "supergroup").reply_text("pong")
    assert client.calls[-1]["reply_to_message_id"] == 7

    # explicit quote overrides
    _msg(client).reply_text("pong", quote=True)
    assert client.calls[-1]["reply_to_message_id"] == 7
    _msg(client, "supergroup").reply_text("pong", quote=False)
    assert client.calls[-1]["reply_to_message_id"] is None
    assert {call.name for call in client.calls} == {"send_message"}


def test_reply_is_alias_of_reply_text():
    assert Message.reply is Message.reply_text


# (reply method, positional args, send method it forwards to)
_REPLY_CASES = [
    ("reply_text", ("pong",), "send_message"),
    ("reply_photo", ("p.jpg",), "send_photo"),
    ("reply_document", ("d.pdf",), "send_document"),
    ("reply_video", ("v.mp4",), "send_video"),
    ("reply_audio", ("a.mp3",), "send_audio"),
    ("reply_voice", ("v.ogg",), "send_voice"),
    ("reply_animation", ("a.gif",), "send_animation"),
    ("reply_sticker", ("s.webp",), "send_sticker"),
    ("reply_video_note", ("n.mp4",), "send_video_note"),
    ("reply_location", (1.5, 2.5), "send_location"),
    ("reply_venue", (1.5, 2.5, "Cafe", "Main St"), "send_venue"),
    ("reply_contact", ("+1555", "Ann"), "send_contact"),
    ("reply_poll", ("Q?", ["a", "b"]), "send_poll"),
    ("reply_media_group", ([],), "send_media_group"),
    ("reply_cached_media", ("FILEID",), "send_cached_media"),
    ("reply_game", ("tetris",), "send_game"),
]


@pytest.mark.parametrize(("method", "args", "send"), _REPLY_CASES)
@pytest.mark.parametrize(
    ("chat_type", "kwargs", "expected"),
    [
        ("private", {}, None),
        ("supergroup", {}, 7),
        ("private", {"quote": True}, 7),
        ("supergroup", {"quote": False}, None),
        ("private", {"reply_to_message_id": 3}, 3),
        ("supergroup", {"quote": False, "reply_to_message_id": 3}, 3),
    ],
)
def test_reply_methods_forward_with_quote_rule(method, args, send, chat_type, kwargs, expected):
    client = RecordingClient()
    getattr(_msg(client, chat_type), method)(*args, **kwargs)
    (call,) = client.calls
    assert call.name == send
    assert call["chat_id"] == 111
    assert call["reply_to_message_id"] == expected


@pytest.mark.parametrize(("method", "args", "send"), _REPLY_CASES)
def test_reply_methods_only_take_what_send_accepts(method, args, send):
    from oxigram import Client

    reply_params = set(inspect.signature(getattr(Message, method)).parameters)
    send_params = set(inspect.signature(getattr(Client, send)).parameters)
    assert reply_params - {"self", "quote", "kwargs"} <= send_params


def test_reply_methods_forward_extra_send_kwargs():
    client = RecordingClient()
    _msg(client).reply_photo("p.jpg", protect_content=True)
    assert client.calls[-1]["protect_content"] is True
    _msg(client).reply_animation("a.gif", unsave=True, file_name="x.gif")
    assert client.calls[-1]["unsave"] is True
    assert client.calls[-1]["file_name"] == "x.gif"


def test_reply_text_takes_schedule_date_and_protect_content():
    when = datetime(2030, 1, 1)
    client = RecordingClient()
    _msg(client).reply_text("later", schedule_date=when, protect_content=True)
    assert client.calls[-1]["schedule_date"] == when
    assert client.calls[-1]["protect_content"] is True


def test_reply_document_takes_thumb_and_file_name_in_pyrogram_order():
    client = RecordingClient()
    _msg(client).reply_document("d.pdf", True, "t.jpg", "cap", file_name="r.pdf")
    call = client.calls[-1]
    assert call["reply_to_message_id"] == 7
    assert call["thumb"] == "t.jpg"
    assert call["caption"] == "cap"
    assert call["file_name"] == "r.pdf"


def test_reply_video_takes_supports_streaming_and_progress():
    def progress(current, total):
        pass

    client = RecordingClient()
    _msg(client).reply_video("v.mp4", supports_streaming=False, progress=progress)
    call = client.calls[-1]
    assert call["supports_streaming"] is False
    assert call["progress"] is progress


def test_delete_bound_method():
    client = RecordingClient()
    _msg(client).delete()
    assert client.calls[-1].name == "delete_messages"
    assert client.calls[-1]["message_ids"] == 7


# -- photos ---------------------------------------------------------------------


def _photo_schema_dict():
    """A schema `photo` with a main size ("x") and one thumbnail ("m")."""
    return {
        "v": 1,
        "file_id": "AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA3gABx4E",
        "file_unique_id": "AgADlTxGpdiU6Ug",
        "width": 1280,
        "height": 720,
        "file_size": 8400,
        "date": 1750000000,
        "ttl_seconds": None,
        "has_stickers": False,
        "thumbs": [
            {
                "v": 1,
                "file_id": "AgACAgIAAwlyZWZlcmVuY2UAApU8RqXYlOlIH9NntbpWXpcACAEAAwIAA20ABx4E",
                "file_unique_id": "AgADlTxGpdiU6Ug",
                "width": 320,
                "height": 180,
                "file_size": 1200,
            }
        ],
    }


def test_message_photo_media():
    m = Message._from_dict(
        None,
        {
            "id": 9,
            "text": None,
            "caption": "look at this",
            "date": 1750000000,
            "outgoing": False,
            "service": None,
            "chat": None,
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": "photo",
            "photo": _photo_schema_dict(),
        },
    )
    # Pyrogram's media typing: the enum member, comparable by value.
    assert m.media == MessageMediaType.PHOTO
    assert m.media == "photo"
    assert m.text is None
    assert m.caption == "look at this"

    photo = m.photo
    assert isinstance(photo, Photo)
    assert photo.width == 1280
    assert photo.height == 720
    assert photo.file_size == 8400
    assert photo.file_id.startswith("AgAC")
    assert photo.date is not None
    assert isinstance(photo.thumbs, list)
    thumb = photo.thumbs[0]
    assert isinstance(thumb, Thumbnail)
    assert thumb.width == 320
    assert thumb.file_id != photo.file_id  # the size rides inside it


def test_message_media_unknown_stays_flag():
    # Other media kinds stay Pyrogram's unknown-media flag (true).
    m = Message._from_dict(
        None,
        {
            "id": 1,
            "text": "x",
            "caption": None,
            "date": 0,
            "outgoing": False,
            "service": None,
            "chat": None,
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": True,
            "photo": None,
        },
    )
    assert m.media is True
    assert m.photo is None

    # An unknown future media kind keeps the raw schema string.
    m = Message._from_dict(
        None,
        {
            "id": 1,
            "text": "x",
            "caption": None,
            "date": 0,
            "outgoing": False,
            "service": None,
            "chat": None,
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": "some_future_kind",
            "photo": None,
        },
    )
    assert m.media == "some_future_kind"


def test_reply_photo_quote_defaults():
    client = RecordingClient()

    # private chat: quote defaults to False
    _msg(client).reply_photo(b"png")
    assert client.calls[-1]["reply_to_message_id"] is None

    # group: quote defaults to True
    _msg(client, "supergroup").reply_photo(b"png")
    assert client.calls[-1]["reply_to_message_id"] == 7

    # explicit quote overrides
    _msg(client).reply_photo(b"png", quote=True)
    assert client.calls[-1]["reply_to_message_id"] == 7
    _msg(client, "supergroup").reply_photo(b"png", quote=False)
    assert client.calls[-1]["reply_to_message_id"] is None

    # the photo and the caption ride along
    _msg(client).reply_photo("/tmp/pic.jpg", caption="hi")
    assert client.calls[-1]["photo"] == "/tmp/pic.jpg"
    assert client.calls[-1]["caption"] == "hi"
    assert {call.name for call in client.calls} == {"send_photo"}


# -- polls ----------------------------------------------------------------------


def _poll_schema_dict():
    """A schema `poll` dict the way the native core emits one."""
    return {
        "v": 1,
        "id": "123456789",
        "question": "Is this a poll question?",
        "options": [
            {"text": "Yes", "voter_count": 3, "data": "AA"},
            {"text": "Maybe", "voter_count": 2, "data": "AQ"},
            {"text": "No", "voter_count": 0, "data": "Ag"},
        ],
        "total_voter_count": 5,
        "is_closed": False,
        "is_anonymous": True,
        "type": "regular",
        "allows_multiple_answers": True,
        "chosen_option_id": 1,
        "correct_option_id": None,
        "explanation": None,
        "explanation_entities": None,
        "open_period": 300,
        "close_date": 200,
    }


def _poll_message_dict(**overrides):
    """A schema poll `message` dict (media contract: `poll` + kind)."""
    message = {
        "v": 1,
        "id": 9,
        "text": None,
        "caption": None,
        "date": 1750000000,
        "outgoing": True,
        "service": None,
        "chat": {
            "v": 1,
            "id": 111,
            "type": "private",
            "title": None,
            "username": None,
            "first_name": "Alice",
            "last_name": None,
        },
        "from_user": None,
        "sender_chat": None,
        "reply_to_message_id": None,
        "media": "poll",
        "poll": _poll_schema_dict(),
    }
    message.update(overrides)
    return message


def test_message_poll_media():
    m = Message._from_dict(None, _poll_message_dict())
    # Pyrogram's media typing: the enum member, comparable by value.
    assert m.media == MessageMediaType.POLL
    assert m.media == "poll"
    # A poll message is a media message with no text and no caption.
    assert m.text is None
    assert m.caption is None

    poll = m.poll
    assert isinstance(poll, Poll)
    assert poll.id == "123456789"  # the Bot API's string shape
    assert poll.question == "Is this a poll question?"
    assert poll.is_anonymous is True
    assert poll.type == PollType.REGULAR
    assert poll.type == "regular"
    assert poll.allows_multiple_answers is True
    assert poll.chosen_option_id == 1
    assert poll.correct_option_id is None
    assert poll.total_voter_count == 5
    assert poll.open_period == 300
    assert poll.close_date is not None

    assert isinstance(poll.options, list)
    option = poll.options[0]
    assert isinstance(option, PollOption)
    assert option.text == "Yes"
    assert option.voter_count == 3
    assert option.data == b"\x00"  # the numbered option bytes, b64-decoded
    assert poll.options[1].data == b"\x01"

    # Pyrogram's json() shape keeps the schema fields.
    assert m.json()["poll"]["id"] == "123456789"
    assert poll.json()["options"][0]["data"] == "AA"
    assert poll.json()["type"] == "regular"


def test_message_quiz_explanation_entities():
    poll = _poll_schema_dict()
    poll.update(
        {
            "type": "quiz",
            "is_anonymous": False,
            "chosen_option_id": None,
            "correct_option_id": 1,
            "explanation": "Nope",
            "explanation_entities": [{"type": "bold", "offset": 0, "length": 4}],
        }
    )
    m = Message._from_dict(None, _poll_message_dict(poll=poll))

    quiz = m.poll
    assert quiz.type == PollType.QUIZ
    assert quiz.is_anonymous is False  # the public-voters inversion
    assert quiz.correct_option_id == 1
    assert quiz.explanation == "Nope"
    assert [e.type for e in quiz.explanation_entities] == ["bold"]


class _CacheProbeClient:
    """The message-cache surface `Message._parse` touches."""

    def __init__(self):
        self.message_cache = {}


def test_parse_does_not_cache_poll_messages():
    """Pyrogram's `# Do not cache poll messages` rule: a poll is stateful,
    so every lookup refetches it and the votes stay fresh. Text messages
    cache as usual."""
    client = _CacheProbeClient()

    async def main():
        poll = await Message._parse(client, _poll_message_dict())
        assert (111, poll.id) not in client.message_cache

        text = await Message._parse(
            client,
            _poll_message_dict(id=10, text="hi", poll=None, media=False, caption=None),
        )
        assert client.message_cache[(111, 10)] is text

    asyncio.run(main())


def test_reply_poll_quote_defaults():
    client = RecordingClient()

    # private chat: quote defaults to False
    _msg(client).reply_poll("Q?", ["Yes", "No"])
    assert client.calls[-1]["reply_to_message_id"] is None

    # group: quote defaults to True
    _msg(client, "supergroup").reply_poll("Q?", ["Yes", "No"])
    assert client.calls[-1]["reply_to_message_id"] == 7

    # the question, the options and the flags ride along
    _msg(client).reply_poll("Q?", ["Yes", "No"], is_anonymous=False)
    assert client.calls[-1]["question"] == "Q?"
    assert client.calls[-1]["options"] == ["Yes", "No"]
    assert client.calls[-1]["is_anonymous"] is False
    assert {call.name for call in client.calls} == {"send_poll"}


def test_chat_member_status_uses_pyrogram_values():
    from oxigram.enums import ChatMemberStatus
    from oxigram.types import ChatMember

    assert ChatMemberStatus("owner") is ChatMemberStatus.OWNER
    assert ChatMemberStatus.BANNED.value == "banned"
    assert ChatMember._from_dict({"status": "owner", "user": {"id": 1}}).status is (
        ChatMemberStatus.OWNER
    )


def test_message_entities_use_the_entity_type_enum():
    from oxigram.enums import MessageEntityType
    from oxigram.types import MessageEntity

    entity = MessageEntity(type="text_mention", offset=0, length=3, user_id=42)
    assert entity.type is MessageEntityType.TEXT_MENTION
    assert entity.user.id == 42
    assert entity._to_native_dict() == {
        "type": "text_mention",
        "offset": 0,
        "length": 3,
        "user_id": 42,
    }
    assert MessageEntity(type="something_new").type is MessageEntityType.UNKNOWN
    assert MessageEntity(type=MessageEntityType.HASHTAG).type is MessageEntityType.HASHTAG


def test_pyrogram_enums_added_for_search_status_and_event_log():
    from oxigram import enums

    assert enums.MessagesFilter.AUDIO_VIDEO_NOTE is enums.MessagesFilter.VIDEO_NOTE
    assert enums.MessagesFilter.PHOTO_VIDEO.value == "photo_video"
    assert enums.UserStatus.LAST_WEEK.value == "last_week"
    assert enums.NextCodeType("fragment_sms") is enums.NextCodeType.FRAGMENT_SMS
    assert enums.ChatEventAction.UNKNOWN.value == "unknown"
    assert len(enums.ChatEventAction) == 25


def test_service_payloads_reactions_and_thread_ids():
    from oxigram.types import (
        Chat,
        ChatReactions,
        Message,
        MessageReactions,
        VideoChatEnded,
        VideoChatMembersInvited,
        VideoChatScheduled,
        VideoChatStarted,
        WebAppData,
    )

    def message(**fields):
        return Message._from_dict(None, {"id": 1, "chat": {"id": -5, "type": "group"}, **fields})

    assert isinstance(message(video_chat_started={}).video_chat_started, VideoChatStarted)
    ended = message(video_chat_ended={"duration": 30}).video_chat_ended
    assert isinstance(ended, VideoChatEnded) and ended.duration == 30
    scheduled = message(video_chat_scheduled={"start_date": 100}).video_chat_scheduled
    assert isinstance(scheduled, VideoChatScheduled)
    assert scheduled.start_date == datetime.fromtimestamp(100)
    invited = message(video_chat_members_invited={"users": [{"id": 5}]}).video_chat_members_invited
    assert isinstance(invited, VideoChatMembersInvited)
    assert invited.users[0].id == 5
    data = message(web_app_data={"data": "d", "button_text": "b"}).web_app_data
    assert isinstance(data, WebAppData) and data.data == "d"
    assert message().video_chat_started is None

    reacted = message(
        reactions={"reactions": [{"emoji": "👍", "count": 3, "chosen_order": 0}]},
        reply_to_top_message_id=9,
    )
    assert isinstance(reacted.reactions, MessageReactions)
    assert reacted.reactions.reactions[0].count == 3
    assert reacted.reply_to_top_message_id == 9

    chat = Chat._from_dict(
        {"id": -5, "type": "group", "available_reactions": {"all_are_enabled": True}}
    )
    assert isinstance(chat.available_reactions, ChatReactions)
    assert chat.available_reactions.all_are_enabled is True


def test_every_type_is_an_object_that_prints_like_pyrogram():
    import inspect
    import json

    from oxigram import types
    from oxigram.types import List, Message, Object, User

    for name, cls in vars(types).items():
        if inspect.isclass(cls) and cls.__module__.startswith("oxigram.types") and cls is not List:
            if name in ("InputPhoneContact",):  # builds the raw object instead
                continue
            assert issubclass(cls, Object), name

    user = User(id=5, first_name="Ann")
    dumped = json.loads(str(user))
    assert dumped["_"] == "User"
    assert dumped["first_name"] == "Ann"
    assert "_client" not in dumped
    assert repr(types.BotCommand("a", "b")).startswith("BotCommand(")

    listed = List([user])
    assert isinstance(listed, list)
    assert json.loads(str(listed))[0]["id"] == 5

    message = Message._from_dict(
        None, {"id": 1, "chat": {"id": 5, "type": "private"}, "from_user": {"id": 5}}
    )
    sentinel = object()
    message.bind(sentinel)  # type: ignore[arg-type]
    assert message._client is sentinel
    assert message.from_user._client is sentinel
    assert message.chat._client is sentinel


def test_inline_query_web_page_and_terms_fields():
    from oxigram import enums
    from oxigram.types import InlineQuery, TermsOfService, WebPage

    query = InlineQuery._from_dict(
        None,
        {
            "id": "1",
            "from_user": {"id": 5},
            "query": "q",
            "offset": "",
            "chat_type": "supergroup",
            "location": {"latitude": 1.0, "longitude": 2.0},
        },
    )
    assert query.chat_type == enums.ChatType.SUPERGROUP
    assert query.location.longitude == 2.0
    assert InlineQuery._from_dict(None, {"id": "2"}).chat_type is None

    page = WebPage._from_dict(
        {
            "id": "9",
            "url": "https://x",
            "photo": {"file_id": "P", "file_unique_id": "U", "width": 1, "height": 1, "date": 1},
            "video": {
                "file_id": "V",
                "file_unique_id": "W",
                "width": 2,
                "height": 2,
                "duration": 3,
            },
        }
    )
    assert page.photo.file_id == "P"
    assert page.video.duration == 3
    assert page.audio is None

    terms = TermsOfService._from_dict(
        {"id": "t", "text": "read", "entities": [{"type": "bold", "offset": 0, "length": 4}]}
    )
    assert terms.entities[0].type == enums.MessageEntityType.BOLD


def test_scheduled_messages_are_flagged():
    from oxigram import filters
    from oxigram.types import Message

    def message(**fields):
        return Message._from_dict(None, {"id": 1, "chat": {"id": 5, "type": "private"}, **fields})

    assert message(scheduled=True).scheduled is True
    assert message().scheduled is False
    assert asyncio.run(filters.scheduled(None, message(scheduled=True)))
    assert not asyncio.run(filters.scheduled(None, message()))


def test_pyrogram_defaults_of_hand_built_types():
    from oxigram.types import ChatPermissions, InlineQueryResultDocument

    assert InlineQueryResultDocument("https://f", "t").mime_type == "application/zip"
    # rights left out stay None, so they print like Pyrogram's (omitted)
    permissions = ChatPermissions(can_send_messages=True)
    assert permissions.can_send_polls is None
    assert '"can_send_polls"' not in str(permissions)
    # received ones carry every right
    received = ChatPermissions._from_dict({"can_send_messages": True})
    assert received is not None and received.can_send_polls is False
