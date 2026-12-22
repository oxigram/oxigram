"""The client surface without Telegram: argument marshaling of the media
senders and edits, download naming, the auth flow, the `_call` bridge,
`get_chat` and `resolve_peer`, against a mock native client (the wire
itself is ``test_live_telegram.py``)."""

from __future__ import annotations

import asyncio
import inspect
import json
import os
import struct
from datetime import UTC

import pytest
from conftest import NativeRecorder
from oxigram import Client, errors, types


def _edited_message(caption="new caption", markup=None):
    """A media message the way an edit echo emits one — caption on a
    photo, and (optionally) the inline keyboard riding along."""
    message = {
        "v": 1,
        "id": 5,
        "text": None,
        "caption": caption,
        "date": 1,
        "outgoing": True,
        "service": None,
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
    return message


_DOCUMENT_MESSAGE = {
    "v": 1,
    "id": 5,
    "text": None,
    "caption": "cap",
    "date": 1,
    "outgoing": True,
    "service": None,
    "chat": None,
    "from_user": None,
    "sender_chat": None,
    "reply_to_message_id": None,
    "media": "document",
    "document": {"file_name": "a.bin", "file_id": "F", "file_size": 1},
    "entities": None,
}

# a poll message the way the native core emits one
_POLL_MESSAGE = {
    "v": 1,
    "id": 5,
    "text": None,
    "caption": None,
    "date": 1,
    "outgoing": True,
    "service": None,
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

# a supergroup's full chat, the way the native core emits one
_FULL_CHAT = {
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

# marked id -> the `resolve_peer` payload: kind, bare id, access hash
_RESOLVE_PEERS = {
    42: {"v": 1, "type": "user", "id": 42, "access_hash": 111},
    -456: {"v": 1, "type": "chat", "id": 456, "access_hash": None},
    -1000000001234: {"v": 1, "type": "channel", "id": 1234, "access_hash": 222},
}


def _download_media(params):
    return b"bytes" if params["file_path"] is None else params["file_path"]


def _download_chunk(params):
    # two chunks then EOF
    return b"x" * params["chunk_size"] if params["chunk_offset"] < 1 else b"ab"


def _sign_in_user(params):
    code = params["phone_code"]
    if code == "bad":
        raise errors.PhoneCodeInvalid  # not raised by the mock's contract
    if code == "2fa":
        raise Exception("mock: session password needed")
    return {"status": "signed_in", "user": {"v": 1, "id": 42, "is_bot": False, "first_name": "A"}}


def _check_password(params):
    if params["password"] == "wrong":
        raise errors.PasswordHashInvalid
    return {"v": 1, "id": 42, "is_bot": False, "first_name": "A"}


def _get_messages(params):
    ids = params["message_ids"] or params["reply_to_message_ids"] or []
    return [
        {
            "v": 1,
            "id": message_id,
            "text": "pinned!",
            "caption": None,
            "date": 1,
            "outgoing": False,
            "service": None,
            "chat": None,
            "from_user": None,
            "sender_chat": None,
            "reply_to_message_id": None,
            "media": False,
        }
        for message_id in ids
    ]


def _replies() -> dict:
    """The native core's canned JSON replies — the shape the coroutine
    bridge produces."""
    return {
        "edit_message_text": lambda params: _edited_message(),
        "edit_message_media": lambda params: _edited_message(),
        "edit_message_reply_markup": lambda params: _edited_message(
            caption="kept caption",
            markup={
                "v": 1,
                "type": "inline",
                "inline_keyboard": [[{"text": "A", "callback_data": "a"}]],
            },
        ),
        "send_document": _DOCUMENT_MESSAGE,
        "send_video": _DOCUMENT_MESSAGE,
        "send_voice": _DOCUMENT_MESSAGE,
        "send_animation": _DOCUMENT_MESSAGE,
        "send_poll": _POLL_MESSAGE,
        "download_media": _download_media,
        "download_chunk": _download_chunk,
        "send_code": {"phone_code_hash": "hash", "type": "app", "timeout": 60},
        "sign_in_user": _sign_in_user,
        "check_password": _check_password,
        "get_password_hint": "hint",
        "resolve_peer": lambda params: _RESOLVE_PEERS[params["chat_id"]],
        # every username in these tests belongs to user 42
        "resolve_username": lambda params: (
            {"v": 1, "id": 42, "type": "bot", "username": params["username"]}
        ),
        "get_chat": _FULL_CHAT,
        "get_messages": _get_messages,
    }


_KEYBOARD = types.InlineKeyboardMarkup([[types.InlineKeyboardButton("A", callback_data="a")]])
_KEYBOARD_JSON = {"type": "inline", "rows": [[{"text": "A", "callback_data": "a"}]]}


def _client() -> tuple[Client, NativeRecorder]:
    app = Client("t_surface", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(_replies())
    # stand the mocked core in for the started client
    object.__setattr__(app, "_client", native)
    return app, native


def test_send_document_marshal():
    app, native = _client()

    async def main():
        message = await app.send_document(111, "file.bin", caption="cap", file_name="a.bin")
        assert isinstance(message, types.Message)
        assert isinstance(message.document, types.Document)
        call = native.calls[0]
        assert call.name == "send_document"
        assert call["chat_id"] == 111
        assert call["document"] == "file.bin"  # not a path, not a URL: stays as given
        assert call["file_name"] == "a.bin"
        assert call["caption"] == "cap"
        assert call["force_document"] is False
        assert call.options == {}
        assert message.document.file_name == "a.bin"

    asyncio.run(main())


def test_send_document_parses_captions():
    app, native = _client()

    async def main():
        await app.send_document(111, "f", caption="**bold**")
        entities = native.calls[0]["entities"]
        assert entities == [{"type": "bold", "offset": 0, "length": 4}]

    asyncio.run(main())


def test_send_video_marshal():
    app, native = _client()

    async def main():
        await app.send_video(
            111, b"bytes", duration=61.0, width=1280, height=720, supports_streaming=False
        )
        call = native.calls[0]
        assert call.name == "send_video"
        assert call["chat_id"] == 111
        assert call["video"] == b"bytes"
        assert call["caption"] == ""
        assert call["ttl_seconds"] is None
        assert call["duration"] == 61.0
        assert (call["width"], call["height"]) == (1280, 720)
        assert call["supports_streaming"] is False

    asyncio.run(main())


def test_send_poll_marshal():
    app, native = _client()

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

        call = native.calls[0]
        assert call.name == "send_poll"
        assert call["chat_id"] == 111
        assert call["question"] == "Is this a poll question?"
        assert call["options"] == ["Yes", "No", "Maybe"]
        assert call["is_anonymous"] is True
        assert call["quiz"] is True
        assert call["correct_option_id"] == 1
        # the explanation parsed with the Pyrogram dialect, like every text
        assert call["solution"] == "Nope"
        assert call["solution_entities"] == [{"type": "bold", "offset": 0, "length": 4}]
        assert call["open_period"] == 300
        assert call["close_date"] == 1750000000

    asyncio.run(main())


def test_send_poll_regular_defaults():
    app, native = _client()

    async def main():
        # any iterable of options works, and the type accepts the raw
        # string value (Pyrogram's enums compare by value)
        await app.send_poll(111, "Q?", ("a", "b"), type="regular")
        call = native.calls[0]
        assert call["options"] == ["a", "b"]
        assert call["is_anonymous"] is True  # Pyrogram's anonymous default
        assert call["quiz"] is False
        assert call["allows_multiple_answers"] is False
        assert call["correct_option_id"] is None
        assert call["solution"] is None  # no explanation: the wire flag stays unset
        assert call["solution_entities"] is None
        assert call["open_period"] is None
        assert call["close_date"] is None

    asyncio.run(main())


def test_download_media_in_memory_and_paths(tmp_path):
    tmp = str(tmp_path)
    app, native = _client()

    async def main():
        data = await app.download_media("FILEID", in_memory=True)
        assert data.read() == b"bytes"
        assert native.calls[0].name == "download_media"
        assert native.calls[0].args == {"file_id": "FILEID", "file_path": None, "file_size": None}

        path = await app.download_media("FILEID", file_name=f"{tmp}/out/thing.bin")
        assert path == os.path.abspath(f"{tmp}/out/thing.bin")
        assert native.calls[1].name == "download_media"
        assert native.calls[1].args == {"file_id": "FILEID", "file_path": path, "file_size": None}

    asyncio.run(main())


def test_download_media_names_files_after_the_media(tmp_path):
    app, native = _client()
    native.replies["download_media"] = lambda params: params["file_path"]
    document = types.Document(
        file_id="DOC", file_name="report.pdf", mime_type="application/pdf", file_size=20_000_000
    )
    message = types.Message(document=document)

    # a media object works as well as its message
    for target in (message, document):
        path = app.download_media(target, file_name=f"{tmp_path}/")
        assert path == str(tmp_path / "report.pdf")
        assert native.last("download_media")["file_id"] == "DOC"
        # the core downloads big files several parts at a time
        assert native.last("download_media")["file_size"] == 20_000_000

    voice = types.Voice(file_id="V", mime_type="audio/ogg")
    path = app.download_media(types.Message(voice=voice), file_name=f"{tmp_path}/")
    assert os.path.basename(path).startswith("voice_")
    assert path.endswith(".oga") or path.endswith(".ogg")


def test_download_media_names_a_bare_file_id_after_its_type(tmp_path):
    """As in Pyrogram, a bare file_id is downloaded as ``<type>_<time>_<n>``
    with that type's extension, read from the id itself."""
    app, native = _client()
    native.replies["download_media"] = lambda params: params["file_path"]
    tail = "ADAwAD___________-_________x4AAwQAAx4E"  # after the type word
    cases = {
        "AgADAwAD___________-_________wAIAQADAgADdwAHHgQ": ("photo_", ".jpg"),
        "CA" + tail: ("sticker_", ".webp"),
        "BQ" + tail: ("document_", ".zip"),
        "Aw" + tail: ("voice_", ".ogg"),
        "DQACAgIAAxRyZWd1bGFyX3JlZl9ub196ZXJvcwADlTxGpdiU6Ugf02e1ulZelx4E": ("video_note_", ".mp4"),
        "not a file id": ("document_", ""),
    }
    for file_id, (prefix, extension) in cases.items():
        name = os.path.basename(app.download_media(file_id, file_name=f"{tmp_path}/"))
        assert name.startswith(prefix), (file_id, name)
        assert os.path.splitext(name)[1] == extension, (file_id, name)


def test_download_media_reports_progress_chunk_by_chunk(tmp_path):
    app, native = _client()
    native.replies["download_chunk"] = lambda params: [b"a" * 524288, b"tail", b""][
        params["chunk_offset"]
    ]
    seen = []
    document = types.Document(file_id="DOC", file_name="big.bin", file_size=524292)
    path = app.download_media(
        document,
        file_name=f"{tmp_path}/",
        progress=lambda current, total, tag: seen.append((current, total, tag)),
        progress_args=("t",),
    )
    assert seen == [(524288, 524292, "t"), (524292, 524292, "t")]
    assert os.path.getsize(path) == 524292

    # a plain callback runs in the client's executor, as in Pyrogram
    import threading

    threads = []
    app.download_media(
        document,
        file_name=f"{tmp_path}/",
        progress=lambda current, total: threads.append(threading.current_thread().name),
    )
    assert len(threads) == 2
    assert all(name.startswith("Handler") for name in threads)


def test_download_media_with_progress_writes_chunks_as_they_arrive(tmp_path):
    app, native = _client()
    target = tmp_path / "big.bin"
    target.write_bytes(b"old")
    chunk = b"a" * 524288
    native.replies["download_chunk"] = lambda params: (
        chunk if params["chunk_offset"] < 3 else b"tail"
    )
    on_disk = []

    async def progress(current, total):
        # complete only at the end: until then the old file stays
        assert target.read_bytes() == b"old"
        [part] = [p for p in tmp_path.iterdir() if p != target]
        on_disk.append((current, part.stat().st_size))

    assert app.download_media("DOC", str(target), progress=progress) == str(target)
    assert target.read_bytes() == chunk * 3 + b"tail"
    # nothing piles up in memory: the full chunks reach the disk at once
    assert on_disk[:3] == [(524288 * n, 524288 * n) for n in (1, 2, 3)]
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.parametrize("how", ["stopped", "failed"])
def test_a_progress_download_that_ends_early_leaves_no_part(tmp_path, how):
    app, native = _client()
    target = tmp_path / "big.bin"
    target.write_bytes(b"old")
    native.replies["download_chunk"] = b"a" * 524288

    def progress(current, total):
        if how == "failed":
            raise RuntimeError("no luck")
        app.stop_transmission()

    if how == "stopped":
        assert app.download_media("DOC", str(target), progress=progress) is None
    else:
        with pytest.raises(RuntimeError, match="no luck"):
            app.download_media("DOC", str(target), progress=progress)
    assert target.read_bytes() == b"old"
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.skipif(os.name == "nt", reason="needs symbolic links")
def test_a_progress_download_follows_links_and_keeps_devices(tmp_path):
    app, native = _client()
    native.replies["download_chunk"] = b"tail"
    (tmp_path / "real").mkdir()
    real = tmp_path / "real" / "file"
    real.write_bytes(b"old")
    link = tmp_path / "link"
    link.symlink_to(real)
    app.download_media("DOC", str(link), progress=lambda *_: None)
    assert link.is_symlink()
    assert real.read_bytes() == b"tail"

    # through a link of our own, so nothing here could replace /dev/null
    null = tmp_path / "null"
    null.symlink_to(os.devnull)
    app.download_media("DOC", str(null), progress=lambda *_: None)
    assert null.is_symlink()
    assert not os.path.isfile(null)


def test_get_file_streams_chunks():
    app, _native = _client()

    async def main():
        chunks = [chunk async for chunk in app.get_file("FILEID", chunk_size=4096)]
        assert chunks == [b"x" * 4096, b"ab"]

    asyncio.run(main())


def test_auth_flow_maps_the_native_surface():
    app, native = _client()

    async def main():
        sent_code = await app.send_code("+55 11 99999-9999")
        assert sent_code.phone_code_hash == "hash"
        # the phone number is stripped to its digits, Pyrogram-style
        assert native.calls[0].name == "send_code"
        assert native.calls[0].args == {"phone_number": "551199999-9999"}

        user = await app.sign_in("551199999-9999", "hash", "12345")
        assert isinstance(user, types.User)
        assert user.id == 42

        user = await app.check_password("right")
        assert user.id == 42
        assert await app.get_password_hint() == "hint"

    asyncio.run(main())


def test_sign_in_maps_the_sign_up_required_status():
    app, native = _client()

    async def main():
        native.replies["sign_in_user"] = {
            "status": "sign_up_required",
            "terms": {"id": "1", "text": "read me"},
        }
        result = await app.sign_in("55", "hash", "123")
        assert isinstance(result, types.TermsOfService)
        assert result.text == "read me"

        native.replies["sign_in_user"] = {"status": "sign_up_required", "terms": None}
        assert await app.sign_in("55", "hash", "123") is False

    asyncio.run(main())


def test_start_without_credentials_raises():
    app = Client("t_nocreds", api_id=None, api_hash=None, workers=1)

    async def main():
        with pytest.raises(ValueError):
            await app.start()

    asyncio.run(main())


def test_call_awaits_native_coroutines_and_maps_native_errors():
    from oxigram._oxigram import OxigramError

    app, native = _client()

    async def failing():
        raise OxigramError(json.dumps({"kind": "rpc", "code": 400, "name": "PEER_ID_INVALID"}))

    async def main():
        assert await app._call(native.download_media, "F", None) == b"bytes"
        with pytest.raises(errors.PeerIdInvalid):
            await app._call(failing)

    asyncio.run(main())


def test_message_bound_reply_video():
    app, native = _client()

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
        assert call.name == "send_video"
        assert call["chat_id"] == -100123
        assert call["duration"] == 5.0
        # quote=True in a supergroup: replies to the triggering message
        assert call["send_options"]["reply_to"]["message_id"] == 9

    asyncio.run(main())


# -- get_chat ---------------------------------------------------------------------


def test_get_chat_parses_full_metadata():
    app, native = _client()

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

        # the pinned message is fetched by the id the full chat carried
        assert isinstance(chat.pinned_message, types.Message)
        assert chat.pinned_message.id == 9
        assert chat.pinned_message.text == "pinned!"
        assert [(call.name, call.args) for call in native.calls] == [
            ("get_chat", {"chat_id": -100123}),
            (
                "get_messages",
                {"chat_id": -100123, "message_ids": [9], "reply_to_message_ids": None},
            ),
        ]

        # bound to the client: the bound admin methods work
        assert chat._bound_client() is app
        assert chat.linked_chat._bound_client() is app

    asyncio.run(main())


def test_get_chat_private_bio_and_username_resolution():
    app, native = _client()

    async def main():
        native.replies["get_chat"] = {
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
        assert [(call.name, call.args) for call in native.calls] == [
            ("resolve_username", {"username": "alice"}),
            ("get_chat", {"chat_id": 42}),
        ]

    asyncio.run(main())


# -- resolve_peer (the raw escape hatch's peer resolver) -------------------------


def _wire_id(obj) -> int:
    """The constructor id an object serializes to — `usable in invoke`."""
    return struct.unpack("<I", obj.write()[:4])[0]


def test_resolve_peer_maps_the_three_input_peer_kinds():
    app, native = _client()

    async def main():
        from oxigram.raw import types as raw_types

        user = await app.resolve_peer(42)
        assert type(user) is raw_types.InputPeerUser
        assert user.user_id == 42
        assert user.access_hash == 111
        assert _wire_id(user) == raw_types.InputPeerUser.ID

        chat = await app.resolve_peer(-456)
        assert type(chat) is raw_types.InputPeerChat
        assert chat.chat_id == 456  # the bare id, sign unwrapped
        assert _wire_id(chat) == raw_types.InputPeerChat.ID

        channel = await app.resolve_peer(-1000000001234)
        assert type(channel) is raw_types.InputPeerChannel
        assert channel.channel_id == 1234
        assert channel.access_hash == 222
        assert _wire_id(channel) == raw_types.InputPeerChannel.ID

        assert [(call.name, call.args) for call in native.calls] == [
            ("resolve_peer", {"chat_id": 42}),
            ("resolve_peer", {"chat_id": -456}),
            ("resolve_peer", {"chat_id": -1000000001234}),
        ]

    asyncio.run(main())


def test_resolve_peer_me_and_self_map_to_input_peer_self():
    app, native = _client()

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
        assert [(call.name, call.args) for call in native.calls] == [
            ("resolve_username", {"username": "durov"}),
            ("resolve_peer", {"chat_id": 42}),
        ]

    asyncio.run(main())


def test_resolve_peer_rejects_phone_numbers():
    """Pyrogram resolves phone numbers from its own session storage;
    oxigram keeps no phone index, so the lookup misses the same way
    Pyrogram's does for an unknown number. Only digit strings are
    phone-shaped — Pyrogram strips `@`, `+` and whitespace, and anything
    that still fails `int()` (a dash, a letter) is treated as a username
    instead; oxigram routes it the same way."""
    app, native = _client()

    async def main():
        for peer_id in ("+15551234567", "5511999999999"):
            with pytest.raises(errors.PeerIdInvalid):
                await app.resolve_peer(peer_id)

        assert native.calls == []

        # the Pyrogram quirk: "99999-9999" is not int()-able, so the
        # cleaned string goes to the username path, not the phone path
        await app.resolve_peer("+55 11 99999-9999")
        assert [(call.name, call.args) for call in native.calls] == [
            ("resolve_username", {"username": "551199999-9999"}),
            ("resolve_peer", {"chat_id": 42}),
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

    async def main():
        message = await app.edit_message_caption(
            111,
            5,
            "cap **two**",
            reply_markup=_KEYBOARD,
        )
        assert isinstance(message, types.Message)
        assert message.caption == "new caption"  # from the canned reply
        assert message.photo.file_id == "F"

        call = native.calls[0]
        assert call.name == "edit_message_text"
        assert set(call.args) == {
            "chat_id",
            "message_id",
            "text",
            "link_preview",
            "reply_markup",
            "entities",
            "invert_media",
            "web_page",
            "business_connection_id",
            "rich_message",
            "rich_media",
        }
        assert (call["chat_id"], call["message_id"]) == (111, 5)
        assert call["invert_media"] is False
        assert call["text"] == "cap two"  # the Pyrogram dialect ran, like every text
        assert call["link_preview"] is True
        assert call["reply_markup"] == _KEYBOARD_JSON
        assert call["entities"] == [{"type": "bold", "offset": 4, "length": 3}]

    asyncio.run(main())


def test_edit_message_media_marshal():
    app, native = _client()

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
            reply_markup=_KEYBOARD,
        )
        assert isinstance(message, types.Message)
        assert message.caption == "new caption"  # from the canned reply

        call = native.calls[0]
        assert call.name == "edit_message_media"
        assert (call["chat_id"], call["message_id"]) == (111, 5)
        assert call["media"] == b"bytes"
        assert call["media_meta"] == {
            "kind": "video",
            "has_spoiler": True,
            "show_caption_above_media": False,
            "width": 1280,
            "height": 720,
            "duration": 61,
            "supports_streaming": False,
        }
        assert call["thumb"] == b"thumb"
        assert call["caption"] == "v cap"  # the Pyrogram dialect ran
        assert call["entities"] == [{"type": "bold", "offset": 2, "length": 3}]
        assert call["reply_markup"] == _KEYBOARD_JSON

    asyncio.run(main())


def test_edit_message_media_keeps_the_caption_when_none():
    """A caption of None leaves the message text unset on the wire —
    Pyrogram's contract: only an explicit caption is written."""
    app, native = _client()

    async def main():
        media = types.InputMediaPhoto("https://example.com/p.png", caption=None)
        await app.edit_message_media(111, 5, media)

        call = native.calls[0]
        assert call.name == "edit_message_media"
        assert call["media"] == "https://example.com/p.png"
        assert call["media_meta"] == {
            "kind": "photo",
            "has_spoiler": False,
            "show_caption_above_media": False,
        }
        assert call["thumb"] is None  # photos carry no thumb attribute
        assert call["caption"] is None
        assert call["entities"] is None
        assert call["reply_markup"] is None

    asyncio.run(main())


def test_edit_message_media_reads_file_objects():
    """A binary file object is read into bytes, its ``.name`` naming the
    upload (the same normalization every send method applies)."""
    app, native = _client()

    async def main():
        import io

        buf = io.BytesIO(b"data")
        buf.name = "clip.mp4"
        await app.edit_message_media(111, 5, types.InputMediaVideo(buf))

        call = native.calls[0]
        assert call["media"] == b"data"
        assert call["media_meta"]["file_name"] == "clip.mp4"

    asyncio.run(main())


def test_edit_message_reply_markup_marshal():
    app, native = _client()

    async def main():
        message = await app.edit_message_reply_markup(
            111,
            5,
            types.InlineKeyboardMarkup([[types.InlineKeyboardButton("A", callback_data="a")]]),
        )
        assert native.calls[0].name == "edit_message_reply_markup"
        assert native.calls[0].args == {
            "chat_id": 111,
            "message_id": 5,
            "reply_markup": _KEYBOARD_JSON,
            "business_connection_id": None,
        }

        # the echo's keyboard parses back into the markup type
        assert isinstance(message.reply_markup, types.InlineKeyboardMarkup)
        button = message.reply_markup.inline_keyboard[0][0]
        assert isinstance(button, types.InlineKeyboardButton)
        assert (button.text, button.callback_data) == ("A", "a")
        # the caption stayed untouched (the markup-only edit touches nothing else)
        assert message.caption == "kept caption"

        # no markup argument clears the keyboard
        await app.edit_message_reply_markup(111, 5)
        assert native.calls[1].name == "edit_message_reply_markup"
        assert native.calls[1].args == {
            "chat_id": 111,
            "message_id": 5,
            "reply_markup": None,
            "business_connection_id": None,
        }

    asyncio.run(main())


def test_message_bound_edit_methods():
    app, native = _client()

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
        assert native.calls[0].name == "edit_message_text"
        assert (native.calls[0]["chat_id"], native.calls[0]["message_id"]) == (-100123, 9)

        await message.edit_media(types.InputMediaPhoto("FID"))
        assert native.calls[1].name == "edit_message_media"
        assert (native.calls[1]["chat_id"], native.calls[1]["message_id"]) == (-100123, 9)

        await message.edit_reply_markup()
        assert native.calls[2].name == "edit_message_reply_markup"
        assert native.calls[2].args == {
            "chat_id": -100123,
            "message_id": 9,
            "reply_markup": None,
            "business_connection_id": None,
        }

    asyncio.run(main())


def test_callback_query_bound_edits():
    """The three `CallbackQuery.edit_message_*` shortcuts target the stub
    message's chat and id."""
    app, native = _client()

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
        assert native.calls[0].name == "edit_message_text"
        assert (native.calls[0]["chat_id"], native.calls[0]["message_id"]) == (-100123, 5)

        await cq.edit_message_media(types.InputMediaPhoto("FID"))
        assert native.calls[1].name == "edit_message_media"
        assert (native.calls[1]["chat_id"], native.calls[1]["message_id"]) == (-100123, 5)

        await cq.edit_message_reply_markup()
        assert native.calls[2].name == "edit_message_reply_markup"
        assert native.calls[2].args == {
            "chat_id": -100123,
            "message_id": 5,
            "reply_markup": None,
            "business_connection_id": None,
        }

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


@pytest.mark.parametrize(
    ("message_ids", "sent"),
    [(7, [7]), ((7, 8), [7, 8]), (iter([9]), [9]), ([1, 2, 3], [1, 2, 3])],
)
def test_delete_messages_takes_any_iterable_and_returns_the_count(message_ids, sent):
    app, native = _client()
    native.replies["delete_messages"] = lambda params: len(params["message_ids"])

    deleted = app.delete_messages(111, message_ids, revoke=False)
    assert deleted == len(sent)
    call = native.last("delete_messages")
    assert call.args == {
        "chat_id": 111,
        "message_ids": sent,
        "revoke": False,
        "business_connection_id": None,
    }


def test_pin_chat_message_follows_pyrogram():
    app, native = _client()
    native.replies["pin_chat_message"] = {
        "v": 1,
        "id": 9,
        "service": "pinned_message",
        "chat": {"v": 1, "id": 111, "type": "private"},
    }

    # positional order is Pyrogram's: disable_notification, then both_sides
    message = app.pin_chat_message(111, 5, True, True)
    assert isinstance(message, types.Message)
    assert message.id == 9
    assert native.last("pin_chat_message").args == {
        "chat_id": 111,
        "message_id": 5,
        "disable_notification": True,
        "both_sides": True,
        "business_connection_id": None,
    }

    native.replies["pin_chat_message"] = None
    assert app.pin_chat_message(111, 5) is None
    assert native.last("pin_chat_message")["both_sides"] is False


def test_unpin_chat_message_defaults_to_the_latest_pin():
    app, native = _client()
    assert app.unpin_chat_message(111) is True
    assert native.last("unpin_chat_message").args == {
        "chat_id": 111,
        "message_id": 0,
        "business_connection_id": None,
    }


def test_get_chat_members_pages_through_the_core():
    from oxigram.enums import ChatMembersFilter

    app, native = _client()
    roster = [{"status": "member", "user": {"id": i, "first_name": f"u{i}"}} for i in range(450)]

    def page(params):
        start = params["offset"]
        return {"total": 450, "members": roster[start : start + params["limit"]]}

    native.replies["get_chat_members"] = page

    async def collect(**kwargs):
        return [m async for m in app.get_chat_members(-100123, **kwargs)]

    everyone = asyncio.run(collect())
    assert [m.user.id for m in everyone] == list(range(450))
    # paging stops at the first empty page
    assert [call["offset"] for call in native.calls] == [0, 200, 400, 450]
    assert native.calls[0]["filter"] == "search"

    native.calls.clear()
    some = asyncio.run(collect(query="bob", limit=250, filter=ChatMembersFilter.BANNED))
    assert len(some) == 250
    assert [(c["offset"], c["limit"]) for c in native.calls] == [(0, 200), (200, 50)]
    assert {(c["query"], c["filter"]) for c in native.calls} == {("bob", "banned")}


def test_ban_and_restrict_take_a_datetime_until_date():
    from datetime import datetime

    app, native = _client()
    native.default = None
    native.replies["restrict_chat_member"] = {
        "v": 1,
        "id": -100123,
        "type": "supergroup",
        "title": "G",
    }
    until = datetime(2031, 5, 6, tzinfo=UTC)
    # no service message: True, as in Pyrogram
    assert app.ban_chat_member(-100123, 42, until) is True
    assert native.last("ban_chat_member")["until_date"] == int(until.timestamp())
    chat = app.restrict_chat_member(-100123, 42, types.ChatPermissions(), until)
    assert isinstance(chat, types.Chat)
    assert chat.id == -100123
    assert native.last("restrict_chat_member")["until_date"] == int(until.timestamp())
    native.replies["ban_chat_member"] = {
        "v": 1,
        "id": 7,
        "service": "left_chat_members",
        "chat": {"v": 1, "id": -100123, "type": "supergroup"},
    }
    kicked = app.ban_chat_member(-100123, 42)
    assert isinstance(kicked, types.Message)
    assert native.last("ban_chat_member")["until_date"] is None


def test_get_users_takes_usernames_me_and_iterables():
    app, native = _client()
    app.me = types.User(id=1, first_name="Me")
    native.replies["resolve_username"] = {"id": 7}
    native.replies["get_users"] = lambda params: (
        [{"id": user_id, "first_name": f"u{user_id}"} for user_id in params["user_ids"]]
    )

    assert app.get_users("@Someone").id == 7
    assert native.last("resolve_username")["username"] == "someone"
    users = app.get_users(("me", 5))
    assert [user.id for user in users] == [1, 5]
    assert native.last("get_users")["user_ids"] == [1, 5]


@pytest.mark.parametrize("chat_id", ["+1 555 0100", "-100123", ""])
def test_numeric_and_empty_strings_are_not_usernames(chat_id):
    app, _native = _client()
    with pytest.raises(errors.PeerIdInvalid):
        asyncio.run(app._resolve_chat_id(chat_id))


def test_an_unknown_username_is_username_not_occupied():
    app, native = _client()
    native.replies["resolve_username"] = None
    with pytest.raises(errors.UsernameNotOccupied):
        asyncio.run(app._resolve_chat_id("nobody_here"))


@pytest.mark.parametrize(
    ("method", "positional"),
    [
        # Pyrogram's positional order; oxigram's extras come after it
        (
            Client.send_game,
            [
                "chat_id",
                "game_short_name",
                "disable_notification",
                "reply_to_message_id",
                "protect_content",
                "reply_markup",
            ],
        ),
        (
            types.CallbackQuery.edit_message_text,
            ["text", "parse_mode", "disable_web_page_preview", "reply_markup"],
        ),
        (
            types.Message.reply_photo,
            [
                "photo",
                "quote",
                "caption",
                "parse_mode",
                "caption_entities",
                "has_spoiler",
                "ttl_seconds",
                "disable_notification",
                "reply_to_message_id",
                "reply_markup",
                "progress",
                "progress_args",
            ],
        ),
    ],
)
def test_positional_order_follows_pyrogram(method, positional):
    params = [name for name in inspect.signature(method).parameters if name != "self"]
    assert params[: len(positional)] == positional


def test_mime_type_helpers():
    app = Client("t_mime", api_id=1, api_hash="h")
    assert app.guess_mime_type("photo.JPG") == "image/jpeg"
    assert app.guess_mime_type("no-extension") is None
    assert app.guess_extension("image/jpeg") == ".jpg"
    assert app.guess_extension("application/x-not-a-thing") is None
    # animated stickers, which Python's registry does not know
    assert app.guess_mime_type("anim.TGS") == "application/x-tgsticker"
    assert app.guess_extension("application/x-tgsticker") == ".tgs"
