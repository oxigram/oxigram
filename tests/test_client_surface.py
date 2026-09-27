"""The client surface without Telegram: argument marshaling of the
new send methods, the download naming rules, the auth-flow mapping, the
coroutine-bridge `_call`, and `resolve_peer`'s InputPeer mapping (a mock
native client stands in for the core; everything real is
``test_live_telegram.py``)."""

from __future__ import annotations

import asyncio
import json
import struct
from typing import ClassVar

import pytest
from oxigram import Client, errors, types


class MockNative:
    """The native core's method surface, as async functions returning
    canned JSON — the shape the coroutine bridge produces."""

    def __init__(self):
        self.calls: list[tuple] = []

    async def _record(self, name, *args):
        self.calls.append((name, *args))
        return getattr(self, f"_{name}")(*args)

    async def send_document(self, *args):
        return await self._record("send_document", *args)

    async def send_video(self, *args):
        return await self._record("send_video", *args)

    async def send_voice(self, *args):
        return await self._record("send_voice", *args)

    async def send_animation(self, *args):
        return await self._record("send_animation", *args)

    async def send_poll(self, *args):
        return await self._record("send_poll", *args)

    async def download_media(self, *args):
        return await self._record("download_media", *args)

    async def download_chunk(self, *args):
        return await self._record("download_chunk", *args)

    async def send_code(self, *args):
        return await self._record("send_code", *args)

    async def sign_in_user(self, *args):
        return await self._record("sign_in_user", *args)

    async def check_password(self, *args):
        return await self._record("check_password", *args)

    async def get_password_hint(self, *args):
        return await self._record("get_password_hint", *args)

    async def resolve_peer(self, *args):
        return await self._record("resolve_peer", *args)

    async def resolve_username(self, *args):
        return await self._record("resolve_username", *args)

    async def get_chat(self, *args):
        return await self._record("get_chat", *args)

    async def get_messages(self, *args):
        return await self._record("get_messages", *args)

    async def edit_message_text(self, *args):
        return await self._record("edit_message_text", *args)

    async def edit_message_media(self, *args):
        return await self._record("edit_message_media", *args)

    async def edit_message_reply_markup(self, *args):
        return await self._record("edit_message_reply_markup", *args)

    # canned replies ------------------------------------------------------

    def _edited_message(self, caption="new caption", markup=None):
        """A media message the way an edit echo emits one — caption on a
        photo, and (optionally) the inline keyboard riding along."""
        message = {
            "v": 1,
            "id": 5,
            "text": None,
            "caption": caption,
            "date": 1,
            "outgoing": True,
            "service": False,
            "chat": {"v": 1, "id": 111, "type": "private"},
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": "photo",
            "photo": {"file_id": "F", "file_unique_id": "U", "width": 2, "height": 2, "date": 1},
            "entities": None,
            "reply_markup": None,
        }
        if markup is not None:
            message["reply_markup"] = markup
        return json.dumps(message)

    def _edit_message_text(self, *args):
        return self._edited_message()

    _edit_message_media = _edit_message_text

    def _edit_message_reply_markup(self, *args):
        return self._edited_message(
            caption="kept caption",
            markup={"v": 1, "inline_keyboard": [[{"text": "A", "callback_data": "a"}]]},
        )

    def _send_document(self, *args):
        return json.dumps(
            {
                "v": 1,
                "id": 5,
                "text": None,
                "caption": "cap",
                "date": 1,
                "outgoing": True,
                "service": False,
                "chat": None,
                "from_user": None,
                "sender_chat": None,
                "reply_to_message_id": None,
                "media": "document",
                "document": {"file_name": "a.bin", "file_id": "F", "file_size": 1},
                "entities": None,
            }
        )

    _send_video = _send_document
    _send_voice = _send_document
    _send_animation = _send_document

    def _send_poll(self, *args):
        # a poll message the way the native core emits one
        return json.dumps(
            {
                "v": 1,
                "id": 5,
                "text": None,
                "caption": None,
                "date": 1,
                "outgoing": True,
                "service": False,
                "chat": None,
                "from_user": None,
                "sender_chat": None,
                "reply_to_message_id": None,
                "media": "poll",
                "poll": {
                    "v": 1,
                    "id": "123",
                    "question": "Q?",
                    "options": [
                        {"text": "Yes", "voter_count": 0, "data": "AA"},
                        {"text": "No", "voter_count": 0, "data": "AQ"},
                    ],
                    "total_voter_count": 0,
                    "is_closed": False,
                    "is_anonymous": True,
                    "type": "regular",
                    "allows_multiple_answers": False,
                    "chosen_option_id": None,
                    "correct_option_id": None,
                    "explanation": None,
                    "explanation_entities": None,
                    "open_period": None,
                    "close_date": None,
                },
                "entities": None,
            }
        )

    def _download_media(self, file_id, path=None):
        if path is None:
            return b"bytes"
        return path

    def _download_chunk(self, file_id, offset, size):
        # two chunks then EOF
        return b"x" * size if offset < 1 else b"ab"

    def _send_code(self, phone):
        return json.dumps({"phone_code_hash": "hash", "type": "app", "timeout": 60})

    def _sign_in_user(self, phone, hash_, code):
        if code == "bad":
            raise errors.PhoneCodeInvalid  # not raised by the mock's contract
        if code == "2fa":
            raise Exception("mock: session password needed")
        return json.dumps(
            {
                "status": "signed_in",
                "user": {"v": 1, "id": 42, "is_bot": False, "first_name": "A"},
            }
        )

    def _check_password(self, password):
        if password == "wrong":
            raise errors.PasswordHashInvalid
        return json.dumps({"v": 1, "id": 42, "is_bot": False, "first_name": "A"})

    # marked id -> the `resolve_peer` payload: kind, bare id, access hash
    _RESOLVE_PEERS: ClassVar[dict] = {
        42: {"v": 1, "type": "user", "id": 42, "access_hash": 111},
        -456: {"v": 1, "type": "chat", "id": 456, "access_hash": None},
        -1000000001234: {"v": 1, "type": "channel", "id": 1234, "access_hash": 222},
    }

    def _resolve_peer(self, chat_id):
        return json.dumps(self._RESOLVE_PEERS[chat_id])

    def _resolve_username(self, username):
        # every username in these tests belongs to user 42
        return json.dumps({"v": 1, "id": 42, "type": "bot", "username": username})

    def _get_chat(self, chat_id):
        # a supergroup's full chat, the way the native core emits one
        return json.dumps(
            {
                "v": 1,
                "id": -100123,
                "type": "supergroup",
                "title": "Test Group",
                "username": "test_group",
                "first_name": None,
                "last_name": None,
                "dc_id": 4,
                "bio": None,
                "description": "the description",
                "members_count": 7,
                "invite_link": "https://t.me/+abc",
                "has_protected_content": True,
                "sticker_set_name": None,
                "can_set_sticker_set": None,
                "linked_chat": {
                    "v": 1,
                    "id": -100456,
                    "type": "channel",
                    "title": "Linked Channel",
                    "username": "test_channel",
                    "first_name": None,
                    "last_name": None,
                },
                "pinned_message_id": 9,
            }
        )

    def _get_messages(self, chat_id, message_ids=None, reply_to_message_ids=None):
        ids = message_ids or reply_to_message_ids or []
        return json.dumps(
            [
                {
                    "v": 1,
                    "id": message_id,
                    "text": "pinned!",
                    "caption": None,
                    "date": 1,
                    "outgoing": False,
                    "service": False,
                    "chat": None,
                    "from_user": None,
                    "sender_chat": None,
                    "reply_to_message_id": None,
                    "media": False,
                }
                for message_id in ids
            ]
        )

    async def get_password_hint(self, *args):  # noqa: F811 — not reached
        return "hint"


def _client() -> tuple[Client, MockNative]:
    app = Client("t_surface", api_id=1, api_hash="h", workers=1)
    native = MockNative()
    # stand the mocked core in for the started client
    object.__setattr__(app, "_client", native)
    return app, native


def _started(app: Client) -> Client:
    # `run` and friends need a loop; the mock needs no real start
    app.loop = asyncio.new_event_loop()
    return app


def test_send_document_marshal():
    app, native = _client()
    app = _started(app)

    async def main():
        message = await app.send_document(111, "file.bin", caption="cap", file_name="a.bin")
        assert isinstance(message, types.Message)
        assert isinstance(message.document, types.Document)
        name, chat_id, doc, _thumb, file_name, caption, _mode, _ents, force, *_ = native.calls[0]
        assert name == "send_document"
        assert chat_id == 111
        assert doc == "file.bin"  # not a path, not a URL: stays as given
        assert file_name == "a.bin"
        assert caption == "cap"
        assert force is False
        assert message.document.file_name == "a.bin"

    asyncio.run(main())


def test_send_document_parses_captions():
    app, native = _client()
    app = _started(app)

    async def main():
        await app.send_document(111, "f", caption="**bold**")
        entities = native.calls[0][7]
        assert json.loads(entities) == [{"type": "bold", "offset": 0, "length": 4}]

    asyncio.run(main())


def test_send_video_marshal():
    app, native = _client()
    app = _started(app)

    async def main():
        await app.send_video(
            111, b"bytes", duration=61.0, width=1280, height=720, supports_streaming=False
        )
        call = native.calls[0]
        assert call[0] == "send_video"
        # chat, video, caption, parse_mode, entities, spoiler, ttl, duration, w, h...
        assert call[1] == 111
        assert call[2] == b"bytes"
        assert call[3] == ""  # caption
        assert call[7] is None  # ttl
        assert call[8] == 61.0  # duration
        assert (call[9], call[10]) == (1280, 720)
        assert call[13] is False  # supports_streaming

    asyncio.run(main())


def test_send_poll_marshal():
    app, native = _client()
    app = _started(app)

    async def main():
        from datetime import datetime

        from oxigram.enums import PollType

        message = await app.send_poll(
            111,
            "Is this a poll question?",
            ["Yes", "No", "Maybe"],
            type=PollType.QUIZ,
            correct_option_id=1,
            explanation="**Nope**",
            open_period=300,
            close_date=datetime.fromtimestamp(1750000000),
        )
        assert isinstance(message, types.Message)
        assert message.media == "poll"
        assert isinstance(message.poll, types.Poll)
        assert message.poll.question == "Q?"  # from the canned reply
        assert [option.text for option in message.poll.options] == ["Yes", "No"]

        (
            name,
            chat_id,
            question,
            options_json,
            is_anonymous,
            quiz,
            _allows_multiple_answers,
            correct_option_id,
            solution,
            solution_entities,
            open_period,
            close_date,
            *_rest,
        ) = native.calls[0]
        assert name == "send_poll"
        assert chat_id == 111
        assert question == "Is this a poll question?"
        assert json.loads(options_json) == ["Yes", "No", "Maybe"]
        assert is_anonymous is True
        assert quiz is True
        assert correct_option_id == 1
        # the explanation parsed with the Pyrogram dialect, like every text
        assert solution == "Nope"
        assert json.loads(solution_entities) == [{"type": "bold", "offset": 0, "length": 4}]
        assert open_period == 300
        assert close_date == 1750000000

    asyncio.run(main())


def test_send_poll_regular_defaults():
    app, native = _client()
    app = _started(app)

    async def main():
        # any iterable of options works, and the type accepts the raw
        # string value (Pyrogram's enums compare by value)
        await app.send_poll(111, "Q?", ("a", "b"), type="regular")
        (
            _name,
            _chat_id,
            _question,
            options_json,
            is_anonymous,
            quiz,
            allows_multiple_answers,
            correct_option_id,
            solution,
            solution_entities,
            open_period,
            close_date,
            *_rest,
        ) = native.calls[0]
        assert json.loads(options_json) == ["a", "b"]
        assert is_anonymous is True  # Pyrogram's anonymous default
        assert quiz is False
        assert allows_multiple_answers is False
        assert correct_option_id is None
        assert solution is None  # no explanation: the wire flag stays unset
        assert solution_entities is None
        assert open_period is None
        assert close_date is None

    asyncio.run(main())


def test_download_media_in_memory_and_paths():
    app, native = _client()
    app = _started(app)

    async def main():
        data = await app.download_media("FILEID", in_memory=True)
        assert data.read() == b"bytes"
        assert native.calls[0] == ("download_media", "FILEID", None)

        path = await app.download_media("FILEID", file_name="out/thing.bin")
        assert path == "out/thing.bin"
        assert native.calls[1] == ("download_media", "FILEID", "out/thing.bin")

    asyncio.run(main())


def test_get_file_streams_chunks():
    app, _native = _client()
    app = _started(app)

    async def main():
        chunks = [chunk async for chunk in app.get_file("FILEID", chunk_size=4)]
        assert chunks == [b"xxxx", b"ab"]

    asyncio.run(main())


def test_auth_flow_maps_the_native_surface():
    app, native = _client()
    app = _started(app)

    async def main():
        sent_code = await app.send_code("+55 11 99999-9999")
        assert sent_code.phone_code_hash == "hash"
        # the phone number is stripped to its digits, Pyrogram-style
        assert native.calls[0] == ("send_code", "551199999-9999")

        user = await app.sign_in("551199999-9999", "hash", "12345")
        assert isinstance(user, types.User)
        assert user.id == 42

        user = await app.check_password("right")
        assert user.id == 42
        assert await app.get_password_hint() == "hint"

    asyncio.run(main())


def test_sign_in_maps_the_sign_up_required_status():
    app, native = _client()
    app = _started(app)

    async def main():
        native._sign_in_user = lambda *a: json.dumps(
            {"status": "sign_up_required", "terms": {"id": "1", "text": "read me"}}
        )
        result = await app.sign_in("55", "hash", "123")
        assert isinstance(result, types.TermsOfService)
        assert result.text == "read me"

        native._sign_in_user = lambda *a: json.dumps({"status": "sign_up_required", "terms": None})
        assert await app.sign_in("55", "hash", "123") is False

    asyncio.run(main())


def test_call_awaits_native_coroutines_and_plain_values():
    """The bridge accepts both generations: pyo3 awaitables (mocked as
    coroutines) and blocking results."""

    app, native = _client()
    app = _started(app)

    async def main():
        assert await app._call(native.download_media, "F", None) == b"bytes"

        def blocking():
            return "plain"

        assert await app._call(blocking) == "plain"

    asyncio.run(main())


def test_message_bound_reply_video():
    app, native = _client()
    app = _started(app)

    async def main():
        message = types.Message._from_dict(
            app,
            {
                "v": 1,
                "id": 9,
                "text": "hi",
                "caption": None,
                "chat": {"v": 1, "id": -100123, "type": "supergroup"},
                "media": False,
            },
        )
        await message.reply_video("clip.mp4", quote=True, duration=5)
        call = native.calls[0]
        assert call[0] == "send_video"
        assert call[1] == -100123
        assert call[8] == 5.0  # duration
        # quote=True in a supergroup: replies to the triggering message
        assert call[-2] == 9 or 9 in call

    asyncio.run(main())


# -- get_chat ---------------------------------------------------------------------


def test_get_chat_parses_full_metadata():
    app, native = _client()
    app = _started(app)

    async def main():
        from oxigram.enums import ChatType

        chat = await app.get_chat(-100123)
        assert isinstance(chat, types.Chat)
        assert chat.id == -100123
        assert chat.type == ChatType.SUPERGROUP
        assert chat.title == "Test Group"
        assert chat.username == "test_group"
        assert chat.dc_id == 4
        assert chat.description == "the description"
        assert chat.members_count == 7
        assert chat.invite_link == "https://t.me/+abc"
        assert chat.has_protected_content is True
        assert chat.bio is None
        assert chat.sticker_set_name is None

        # the linked discussion chat parses as a Chat of its own
        assert chat.linked_chat is not None
        assert isinstance(chat.linked_chat, types.Chat)
        assert chat.linked_chat.id == -100456
        assert chat.linked_chat.type == ChatType.CHANNEL

        # the pinned message is fetched over the wire, like Pyrogram's
        # second get_messages call, using the id the full chat carried
        assert isinstance(chat.pinned_message, types.Message)
        assert chat.pinned_message.id == 9
        assert chat.pinned_message.text == "pinned!"
        assert native.calls == [
            ("get_chat", -100123),
            ("get_messages", -100123, [9], None),
        ]

        # bound to the client: the bound admin methods work
        assert chat._bound_client() is app
        assert chat.linked_chat._bound_client() is app

    asyncio.run(main())


def test_get_chat_private_bio_and_username_resolution():
    app, native = _client()
    app = _started(app)

    async def main():
        native._get_chat = lambda chat_id: json.dumps(
            {
                "v": 1,
                "id": 42,
                "type": "private",
                "title": None,
                "username": "alice",
                "first_name": "Alice",
                "last_name": None,
                "dc_id": None,
                "bio": "the bio",
                "description": None,
                "members_count": None,
                "invite_link": None,
                "has_protected_content": None,
                "sticker_set_name": None,
                "can_set_sticker_set": None,
                "linked_chat": None,
                "pinned_message_id": None,
            }
        )

        # a @username resolves first (the canned username map says user 42);
        # the marked id is what the core receives
        chat = await app.get_chat("@alice")
        assert chat.first_name == "Alice"
        assert chat.bio == "the bio"
        assert chat.description is None
        assert chat.members_count is None
        assert chat.linked_chat is None
        # no pinned message id: no second round trip
        assert chat.pinned_message is None
        assert native.calls == [
            ("resolve_username", "alice"),
            ("get_chat", 42),
        ]

    asyncio.run(main())


# -- resolve_peer (the raw escape hatch's peer resolver) -------------------------


def _wire_id(obj) -> int:
    """The constructor id an object serializes to — `usable in invoke`."""
    return struct.unpack("<I", obj.write()[:4])[0]


def test_resolve_peer_maps_the_three_input_peer_kinds():
    app, native = _client()
    app = _started(app)

    async def main():
        from oxigram.raw import types as raw_types

        user = await app.resolve_peer(42)
        assert type(user) is raw_types.InputPeerUser
        assert user.user_id == 42
        assert user.access_hash == 111
        assert _wire_id(user) == raw_types.InputPeerUser.CONSTRUCTOR_ID

        chat = await app.resolve_peer(-456)
        assert type(chat) is raw_types.InputPeerChat
        assert chat.chat_id == 456  # the bare id, sign unwrapped
        assert _wire_id(chat) == raw_types.InputPeerChat.CONSTRUCTOR_ID

        channel = await app.resolve_peer(-1000000001234)
        assert type(channel) is raw_types.InputPeerChannel
        assert channel.channel_id == 1234
        assert channel.access_hash == 222
        assert _wire_id(channel) == raw_types.InputPeerChannel.CONSTRUCTOR_ID

        assert native.calls == [
            ("resolve_peer", 42),
            ("resolve_peer", -456),
            ("resolve_peer", -1000000001234),
        ]

    asyncio.run(main())


def test_resolve_peer_me_and_self_map_to_input_peer_self():
    app, native = _client()
    app = _started(app)

    async def main():
        from oxigram.raw import types as raw_types

        for peer_id in ("me", "self"):
            assert type(await app.resolve_peer(peer_id)) is raw_types.InputPeerSelf

        # never touches the core
        assert native.calls == []

    asyncio.run(main())


def test_resolve_peer_resolves_usernames_through_the_core():
    app, native = _client()

    async def main():
        from oxigram.raw import types as raw_types

        user = await app.resolve_peer("@durov")
        assert type(user) is raw_types.InputPeerUser
        assert user.user_id == 42
        assert user.access_hash == 111
        # the username is handed to the core without the @; the marked id
        # it resolved to is what resolve_peer receives
        assert native.calls == [("resolve_username", "durov"), ("resolve_peer", 42)]

    asyncio.run(main())


def test_resolve_peer_rejects_phone_numbers():
    """Pyrogram resolves phone numbers from its own session storage;
    oxigram keeps no phone index, so the lookup misses the same way
    Pyrogram's does for an unknown number. Only digit strings are
    phone-shaped — Pyrogram strips `@`, `+` and whitespace, and anything
    that still fails `int()` (a dash, a letter) is treated as a username
    instead; oxigram routes it the same way."""
    app, native = _client()
    app = _started(app)

    async def main():
        for peer_id in ("+15551234567", "5511999999999"):
            with pytest.raises(errors.PeerIdInvalid):
                await app.resolve_peer(peer_id)

        assert native.calls == []

        # the Pyrogram quirk: "99999-9999" is not int()-able, so the
        # cleaned string goes to the username path, not the phone path
        await app.resolve_peer("+55 11 99999-9999")
        assert native.calls == [
            ("resolve_username", "551199999-9999"),
            ("resolve_peer", 42),
        ]

    asyncio.run(main())


def test_resolve_peer_requires_a_started_client():
    app = Client("t_surface", api_id=1, api_hash="h", workers=1)

    async def main():
        with pytest.raises(ConnectionError):
            await app.resolve_peer(42)

    asyncio.run(main())


# -- edits (text path, media replacement, markup-only) ----------------------------


def test_edit_message_caption_delegates_to_the_text_path():
    """Pyrogram's `edit_message_caption` is a plain delegation to
    `edit_message_text` — the caption travels the text path, entities and
    keyboard included."""
    app, native = _client()
    app = _started(app)

    async def main():
        message = await app.edit_message_caption(
            111,
            5,
            "cap **two**",
            reply_markup=[[("A", "a")]],
        )
        assert isinstance(message, types.Message)
        assert message.caption == "new caption"  # from the canned reply
        assert message.photo.file_id == "F"

        name, chat_id, message_id, text, parse_mode, preview, markup_json, entities_json = (
            native.calls[0]
        )
        assert name == "edit_message_text"
        assert (chat_id, message_id) == (111, 5)
        assert text == "cap two"  # the Pyrogram dialect ran, like every text
        assert parse_mode == "markdown"  # the client default
        assert preview is True
        assert json.loads(markup_json) == [[{"text": "A", "callback_data": "a"}]]
        assert json.loads(entities_json) == [{"type": "bold", "offset": 4, "length": 3}]

    asyncio.run(main())


def test_edit_message_media_marshal():
    app, native = _client()
    app = _started(app)

    async def main():
        media = types.InputMediaVideo(
            b"bytes",
            thumb=b"thumb",
            caption="v **cap**",
            width=1280,
            height=720,
            duration=61,
            supports_streaming=False,
            has_spoiler=True,
        )
        message = await app.edit_message_media(
            111,
            5,
            media,
            reply_markup=[[("A", "a")]],
        )
        assert isinstance(message, types.Message)
        assert message.caption == "new caption"  # from the canned reply

        (
            name,
            chat_id,
            message_id,
            value,
            media_json,
            thumb,
            caption,
            parse_mode,
            entities_json,
            markup_json,
        ) = native.calls[0]
        assert name == "edit_message_media"
        assert (chat_id, message_id) == (111, 5)
        assert value == b"bytes"
        assert json.loads(media_json) == {
            "kind": "video",
            "has_spoiler": True,
            "width": 1280,
            "height": 720,
            "duration": 61,
            "supports_streaming": False,
        }
        assert thumb == b"thumb"
        assert caption == "v cap"  # the Pyrogram dialect ran
        assert parse_mode == "markdown"  # the client default (media had none)
        assert json.loads(entities_json) == [{"type": "bold", "offset": 2, "length": 3}]
        assert json.loads(markup_json) == [[{"text": "A", "callback_data": "a"}]]

    asyncio.run(main())


def test_edit_message_media_keeps_the_caption_when_none():
    """A caption of None leaves the message text unset on the wire —
    Pyrogram's contract: only an explicit caption is written."""
    app, native = _client()
    app = _started(app)

    async def main():
        media = types.InputMediaPhoto("https://example.com/p.png", caption=None)
        await app.edit_message_media(111, 5, media)

        name, _chat, _id, value, media_json, thumb, caption, _mode, entities_json, markup = (
            native.calls[0]
        )
        assert name == "edit_message_media"
        assert value == "https://example.com/p.png"
        assert json.loads(media_json) == {"kind": "photo", "has_spoiler": False}
        assert thumb is None  # photos carry no thumb attribute
        assert caption is None
        assert entities_json is None
        assert markup is None

    asyncio.run(main())


def test_edit_message_media_reads_file_objects():
    """A binary file object is read into bytes, its ``.name`` naming the
    upload (the same normalization every send method applies)."""
    app, native = _client()
    app = _started(app)

    async def main():
        import io

        buf = io.BytesIO(b"data")
        buf.name = "clip.mp4"
        await app.edit_message_media(111, 5, types.InputMediaVideo(buf))

        _name, _chat, _id, value, media_json, *_ = native.calls[0]
        assert value == b"data"
        assert json.loads(media_json)["file_name"] == "clip.mp4"

    asyncio.run(main())


def test_edit_message_reply_markup_marshal():
    app, native = _client()
    app = _started(app)

    async def main():
        message = await app.edit_message_reply_markup(
            111,
            5,
            types.InlineKeyboardMarkup([[types.InlineKeyboardButton("A", callback_data="a")]]),
        )
        assert native.calls[0] == (
            "edit_message_reply_markup",
            111,
            5,
            json.dumps([[{"text": "A", "callback_data": "a"}]]),
        )

        # the echo's keyboard parses back into the markup type
        assert isinstance(message.reply_markup, types.InlineKeyboardMarkup)
        button = message.reply_markup.inline_keyboard[0][0]
        assert isinstance(button, types.InlineKeyboardButton)
        assert (button.text, button.callback_data) == ("A", "a")
        # the caption stayed untouched (the markup-only edit touches nothing else)
        assert message.caption == "kept caption"

        # no markup argument clears the keyboard
        await app.edit_message_reply_markup(111, 5)
        assert native.calls[1] == ("edit_message_reply_markup", 111, 5, None)

    asyncio.run(main())


def test_message_bound_edit_methods():
    app, native = _client()
    app = _started(app)

    async def main():
        message = types.Message._from_dict(
            app,
            {
                "v": 1,
                "id": 9,
                "text": "hi",
                "caption": None,
                "chat": {"v": 1, "id": -100123, "type": "supergroup"},
                "media": False,
            },
        )
        await message.edit_caption("new cap", caption_entities=[])
        assert native.calls[0][0] == "edit_message_text"
        assert native.calls[0][1:3] == (-100123, 9)

        await message.edit_media(types.InputMediaPhoto("FID"))
        assert native.calls[1][0] == "edit_message_media"
        assert native.calls[1][1:3] == (-100123, 9)

        await message.edit_reply_markup()
        assert native.calls[2] == ("edit_message_reply_markup", -100123, 9, None)

    asyncio.run(main())


def test_callback_query_bound_edits():
    """The three `CallbackQuery.edit_message_*` shortcuts target the stub
    message's chat and id, like Pyrogram's bound methods."""
    app, native = _client()
    app = _started(app)

    async def main():
        cq = types.CallbackQuery._from_dict(
            app,
            {
                "v": 1,
                "id": 77,
                "from_user": {"v": 1, "id": 222, "is_bot": False, "first_name": "A"},
                "chat": {"v": 1, "id": -100123, "type": "supergroup"},
                "message_id": 5,
                "data": "pick",
            },
        )
        await cq.edit_message_caption("c")
        assert native.calls[0][0] == "edit_message_text"
        assert native.calls[0][1:3] == (-100123, 5)

        await cq.edit_message_media(types.InputMediaPhoto("FID"))
        assert native.calls[1][0] == "edit_message_media"
        assert native.calls[1][1:3] == (-100123, 5)

        await cq.edit_message_reply_markup()
        assert native.calls[2] == ("edit_message_reply_markup", -100123, 5, None)

        # an inline-mode callback carries no message to edit
        inline = types.CallbackQuery._from_dict(
            app,
            {
                "v": 1,
                "id": 78,
                "from_user": {"v": 1, "id": 222, "is_bot": False, "first_name": "A"},
                "chat": None,
                "message_id": None,
                "data": "pick",
            },
        )
        with pytest.raises(ValueError, match="did not come from a message"):
            await inline.edit_message_caption("c")

    asyncio.run(main())
