"""Chat administration methods against a mock native client: each maps its
Pyrogram arguments onto the native call and answers what Pyrogram does."""

from __future__ import annotations

import asyncio
import inspect
import json
from datetime import datetime

import pytest
from conftest import NativeRecorder
from oxigram import Client, errors


def _client(**replies) -> tuple[Client, NativeRecorder]:
    app = Client("t_chat_admin", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(value):
    """Await a coroutine; a method called outside a loop already ran
    synchronously (see `oxigram.sync`) and is its own result."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


@pytest.mark.parametrize(
    ("method", "args", "native_args"),
    [
        ("set_chat_title", (-100, "T"), {"chat_id": -100, "title": "T"}),
        ("set_chat_description", (-100, "D"), {"chat_id": -100, "description": "D"}),
        (
            "set_chat_protected_content",
            (-100, True),
            {"chat_id": -100, "enabled": True},
        ),
        ("set_slow_mode", (-100, 30), {"chat_id": -100, "seconds": 30}),
        ("set_slow_mode", (-100, None), {"chat_id": -100, "seconds": 0}),
        ("delete_chat_photo", (-100,), {"chat_id": -100}),
        ("set_chat_sticker_set", (-100, "Animals"), {"chat_id": -100, "name": "Animals"}),
        (
            "set_administrator_title",
            (-100, 5, "boss"),
            {"chat_id": -100, "user_id": 5, "title": "boss"},
        ),
    ],
)
def test_setters_return_true(method, args, native_args):
    app, native = _client()
    assert run(getattr(app, method)(*args)) is True
    assert native.last(method).args == native_args


def test_delete_chat_sticker_set_sets_no_set():
    app, native = _client()
    assert run(app.delete_chat_sticker_set(-100)) is True
    assert native.last("set_chat_sticker_set").args == {"chat_id": -100, "name": None}


@pytest.mark.parametrize(
    ("method", "args", "native_args"),
    [
        ("set_chat_username", (-100, None), {"chat_id": -100, "username": ""}),
        ("set_chat_username", (-100, "name"), {"chat_id": -100, "username": "name"}),
        ("mark_chat_unread", (7,), {"chat_id": 7}),
        ("set_send_as_chat", (-100, -200), {"chat_id": -100, "send_as_chat_id": -200}),
        ("delete_user_history", (-100, 5), {"chat_id": -100, "user_id": 5}),
    ],
)
def test_methods_answer_the_native_bool(method, args, native_args):
    for answer in (True, False):
        app, native = _client(**{method: answer})
        assert run(getattr(app, method)(*args)) is answer
        assert native.last(method).args == native_args


@pytest.mark.parametrize(("method", "folder"), [("archive_chats", 1), ("unarchive_chats", 0)])
def test_archive_takes_one_chat_or_several(method, folder):
    app, native = _client()
    assert run(getattr(app, method)(7)) is True
    assert native.last("set_chats_folder").args == {"chat_ids": [7], "folder_id": folder}
    assert run(getattr(app, method)([7, -100])) is True
    assert native.last("set_chats_folder").args == {"chat_ids": [7, -100], "folder_id": folder}


def test_a_wrong_peer_kind_raises_value_error():
    from oxigram._oxigram import OxigramError

    def wrong_kind(_params):
        raise OxigramError(
            json.dumps({"kind": "value", "message": 'The chat_id "7" belongs to a user'})
        )

    app = Client("t_chat_admin", api_id=1, api_hash="h", workers=1)

    class Native(NativeRecorder):
        def __getattr__(self, name):
            call = super().__getattr__(name)

            async def failing(*args, **kwargs):
                await call(*args, **kwargs)
                wrong_kind(None)

            return failing

    object.__setattr__(app, "_client", Native())
    with pytest.raises(ValueError, match="belongs to a user"):
        run(app.set_chat_title(7, "T"))
    assert not isinstance(errors.from_native('{"kind": "value", "message": "x"}'), errors.RPCError)


def _chat_json(chat_id=-1001, chat_type="supergroup", title="G", **extra):
    return {"v": 1, "id": chat_id, "type": chat_type, "title": title, **extra}


def test_set_chat_permissions_sends_the_permissions_and_returns_the_chat():
    from oxigram.types import Chat, ChatPermissions

    app, native = _client(set_chat_permissions=_chat_json())
    chat = run(app.set_chat_permissions(-1001, ChatPermissions(can_send_messages=True)))
    assert isinstance(chat, Chat)
    assert chat.id == -1001
    assert chat._client is app
    call = native.last("set_chat_permissions")
    assert call["chat_id"] == -1001
    assert call["permissions"]["can_send_messages"] is True


@pytest.mark.parametrize(
    "link",
    [
        "https://t.me/+AbC-12_x",
        "t.me/joinchat/AbC-12_x",
        "http://www.telegram.me/+AbC-12_x",
        "https://telegram.dog/joinchat/AbC-12_x",
    ],
)
def test_join_chat_by_invite_link_sends_the_hash(link):
    app, native = _client(join_chat=_chat_json())
    assert run(app.join_chat(link)).title == "G"
    assert native.last("join_chat").args == {"chat_id": None, "invite_hash": "AbC-12_x"}


def test_join_chat_by_id():
    app, native = _client(join_chat=_chat_json())
    run(app.join_chat(-1001))
    assert native.last("join_chat").args == {"chat_id": -1001, "invite_hash": None}


def test_leave_add_create_and_delete():
    app, native = _client(
        create_group=_chat_json(-5, "group"),
        create_channel=_chat_json(-1009, "channel"),
    )
    assert run(app.leave_chat(-5)) is True
    assert native.last("leave_chat").args == {"chat_id": -5, "delete": False}
    assert run(app.add_chat_members(-5, 7)) is True
    assert native.last("add_chat_members").args == {
        "chat_id": -5,
        "user_ids": [7],
        "forward_limit": 100,
    }
    assert run(app.add_chat_members(-5, (7, 8), 0)) is True
    assert native.last("add_chat_members")["user_ids"] == [7, 8]

    group = run(app.create_group("G", 7))
    assert group.type.value == "group"
    assert native.last("create_group").args == {"title": "G", "user_ids": [7]}

    run(app.create_supergroup("S", "about"))
    assert native.last("create_channel").args == {
        "title": "S",
        "description": "about",
        "megagroup": True,
    }
    channel = run(app.create_channel("C"))
    assert channel.type.value == "channel"
    assert native.last("create_channel").args == {
        "title": "C",
        "description": "",
        "megagroup": False,
    }

    for method in ("delete_channel", "delete_supergroup"):
        assert run(getattr(app, method)(-1009)) is True
        assert native.last("delete_channel").args == {"chat_id": -1009}


def test_chat_lists_and_counts():
    chats = [
        {"v": 1, "id": 42, "type": "private", "first_name": "Me"},
        {"v": 1, "id": -1003, "type": "channel", "title": "Mine", "distance": 120},
    ]
    app, native = _client(get_chat_online_count=3, get_send_as_chats=chats, get_nearby_chats=chats)
    assert run(app.get_chat_online_count(-1001)) == 3

    send_as = run(app.get_send_as_chats(-1001))
    assert [chat.id for chat in send_as] == [42, -1003]
    assert native.last("get_send_as_chats").args == {"chat_id": -1001}

    nearby = run(app.get_nearby_chats(1.5, -2.5))
    assert nearby[1].distance == 120
    assert nearby[0].distance is None
    assert native.last("get_nearby_chats").args == {"latitude": 1.5, "longitude": -2.5}


def test_set_chat_photo_reads_file_objects_and_passes_the_rest(tmp_path):
    import io

    app, native = _client()
    assert run(app.set_chat_photo(-1001, photo="AgACAgIAAx0")) is True
    assert native.last("set_chat_photo").args == {
        "chat_id": -1001,
        "photo": "AgACAgIAAx0",
        "video": None,
        "video_start_ts": None,
    }
    path = tmp_path / "p.jpg"
    path.write_bytes(b"jpg")
    run(app.set_chat_photo(-1001, photo=path, video=io.BytesIO(b"mp4"), video_start_ts=1.5))
    assert native.last("set_chat_photo").args == {
        "chat_id": -1001,
        "photo": str(path),
        "video": b"mp4",
        "video_start_ts": 1.5,
    }


@pytest.mark.parametrize(
    ("bound", "args", "kwargs", "method", "expected_args", "expected_kwargs"),
    [
        ("add_members", ([1, 2],), {}, "add_chat_members", (-1001, [1, 2], 100), {}),
        ("join", (), {}, "join_chat", ("grp",), {}),
        ("leave", (), {}, "leave_chat", (-1001,), {}),
        ("archive", (), {}, "archive_chats", (-1001,), {}),
        ("unarchive", (), {}, "unarchive_chats", (-1001,), {}),
        ("mark_unread", (), {}, "mark_chat_unread", (-1001,), {}),
        ("set_title", ("T",), {}, "set_chat_title", (-1001, "T"), {}),
        ("set_description", ("D",), {}, "set_chat_description", (-1001, "D"), {}),
        (
            "set_photo",
            (),
            {"photo": "p.jpg"},
            "set_chat_photo",
            (-1001,),
            {"photo": "p.jpg", "video": None, "video_start_ts": None},
        ),
        ("set_protected_content", (True,), {}, "set_chat_protected_content", (-1001, True), {}),
        ("unpin_all_messages", (), {}, "unpin_all_chat_messages", (-1001,), {}),
        ("export_invite_link", (), {}, "export_chat_invite_link", (-1001,), {}),
    ],
)
def test_chat_bound_methods_delegate_with_the_chat_id(
    bound, args, kwargs, method, expected_args, expected_kwargs
):
    from oxigram.types import Chat

    calls = []

    class Recorder:
        def __getattr__(self, name):
            async def call(*a, **kw):
                calls.append((name, a, kw))
                return "ok"

            return call

    chat = Chat._from_dict({"id": -1001, "type": "supergroup", "username": "grp"})
    chat._bind(Recorder())  # type: ignore[arg-type]
    assert run(getattr(chat, bound)(*args, **kwargs)) == "ok"
    assert calls == [(method, expected_args, expected_kwargs)]


def test_chat_event_log_pages_below_the_last_event_and_parses_actions():
    from oxigram import enums, types

    user = {"v": 1, "id": 7, "first_name": "Ann"}
    pages = iter(
        [
            [
                {
                    "id": 30,
                    "date": 3,
                    "user": user,
                    "action": "title_changed",
                    "old_title": "a",
                    "new_title": "b",
                },
                {
                    "id": 20,
                    "date": 2,
                    "user": user,
                    "action": "member_permissions_changed",
                    "old_member_permissions": {"status": "member", "user": user},
                    "new_member_permissions": {"status": "banned", "user": user},
                },
            ],
            [
                {
                    "id": 10,
                    "date": 1,
                    "user": user,
                    "action": "unknown",
                    "raw_action": "channelAdminLogEventActionToggleForum",
                }
            ],
            [],
        ]
    )
    app, native = _client(get_chat_event_log=lambda _: next(pages))
    filters = types.ChatEventFilter(new_restrictions=True, pinned_messages=True)

    async def collect():
        return [e async for e in app.get_chat_event_log(-1001, filters=filters, user_ids=[7])]

    title, ban, unknown = run(collect())
    assert isinstance(title, types.ChatEvent)
    assert title.action == enums.ChatEventAction.TITLE_CHANGED
    assert (title.old_title, title.new_title) == ("a", "b")
    assert title.user.first_name == "Ann"
    assert title.deleted_message is None
    assert ban.new_member_permissions.status == enums.ChatMemberStatus.BANNED
    assert unknown.action == "ChatEventAction.UNKNOWN-types.ChannelAdminLogEventActionToggleForum"

    calls = [c for c in native.calls if c.name == "get_chat_event_log"]
    assert [c["offset_id"] for c in calls] == [0, 20, 10]
    sent = calls[0]["filter"]
    assert sent["ban"] and sent["unkick"] and sent["pinned"]
    assert not sent["join"]
    assert calls[0]["user_ids"] == [7]


def test_chat_members_carry_pyrogram_fields():
    from oxigram import enums, types

    member = types.ChatMember._from_dict(
        {
            "status": "restricted",
            "user": {"id": 5, "first_name": "Ann"},
            "until_date": 100,
            "joined_date": 50,
            "is_member": True,
            "restricted_by": {"id": 6, "first_name": "Bo"},
            "permissions": {"can_send_messages": True},
            "custom_title": None,
        }
    )
    assert member.status == enums.ChatMemberStatus.RESTRICTED
    assert member.until_date == datetime.fromtimestamp(100)
    assert member.joined_date == datetime.fromtimestamp(50)
    assert member.restricted_by.first_name == "Bo"
    assert member.permissions.can_send_messages is True
    assert member.banned_rights is member.permissions
    assert member.chat is None


def test_get_chat_by_invite_link_previews_or_resolves():
    from oxigram import types

    preview = {
        "preview": {
            "title": "Club",
            "type": "supergroup",
            "members_count": 12,
            "photo": None,
            "members": [{"id": 5, "first_name": "Ann"}],
        }
    }
    app, native = _client(check_chat_invite=preview)
    got = run(app.get_chat("https://t.me/+AbC"))
    assert isinstance(got, types.ChatPreview)
    assert (got.title, got.members_count) == ("Club", 12)
    assert got.type.value == "supergroup"
    assert got.members[0].first_name == "Ann"
    assert native.last("check_chat_invite").args == {"invite_hash": "AbC"}

    native.replies["check_chat_invite"] = {"chat_id": -1001}
    native.replies["get_chat"] = _chat_json()
    chat = run(app.get_chat("t.me/joinchat/AbC"))
    assert isinstance(chat, types.Chat)
    assert native.last("get_chat").args == {"chat_id": -1001}
