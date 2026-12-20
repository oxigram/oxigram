"""The handlers beyond messages and queries: each update kind the native
core emits reaches its handler (and decorator) as the Pyrogram type."""

from __future__ import annotations

import asyncio
from datetime import datetime

import pytest
from oxigram import Client, enums, filters, types
from oxigram.handlers import (
    ChatJoinRequestHandler,
    ChatMemberUpdatedHandler,
    ChosenInlineResultHandler,
    DeletedMessagesHandler,
    DisconnectHandler,
    MessageHandler,
    PollHandler,
    UserStatusHandler,
)


def make_client():
    return Client("t_handlers", api_id=1, api_hash="h", workers=1)


def process(app, envelope):
    asyncio.run(app.dispatcher._process({"v": 1, **envelope}))


def collect(app, handler_cls, flt=None):
    seen = []

    async def callback(client, update):
        seen.append(update)

    app.add_handler(handler_cls(callback, flt))
    return seen


def test_deleted_messages_become_id_only_messages_in_their_channel():
    app = make_client()
    seen = collect(app, DeletedMessagesHandler)
    process(
        app,
        {"type": "deleted_messages", "deleted_messages": {"chat_id": -1001, "message_ids": [5, 6]}},
    )
    process(
        app, {"type": "deleted_messages", "deleted_messages": {"chat_id": None, "message_ids": [7]}}
    )
    (in_channel, outside) = seen
    assert [m.id for m in in_channel] == [5, 6]
    assert in_channel[0].chat.id == -1001
    assert in_channel[0].chat.type == enums.ChatType.CHANNEL
    assert outside[0].id == 7
    assert outside[0].chat is None


def test_deleted_messages_filters_pass_when_any_message_matches():
    app = make_client()
    seen = collect(app, DeletedMessagesHandler, filters.chat(-1001))
    process(
        app,
        {"type": "deleted_messages", "deleted_messages": {"chat_id": -1002, "message_ids": [5]}},
    )
    process(
        app,
        {"type": "deleted_messages", "deleted_messages": {"chat_id": -1001, "message_ids": [5]}},
    )
    assert len(seen) == 1


def test_user_status_updates_carry_the_status_and_dates():
    app = make_client()
    seen = collect(app, UserStatusHandler)
    process(
        app,
        {
            "type": "user_status",
            "user": {"id": 5, "first_name": "Ann", "status": "offline", "last_online_date": 100},
        },
    )
    (user,) = seen
    assert isinstance(user, types.User)
    assert user.status == enums.UserStatus.OFFLINE
    assert user.last_online_date == datetime.fromtimestamp(100)
    assert user.next_offline_date is None


def test_polls():
    app = make_client()
    seen = collect(app, PollHandler)
    process(
        app,
        {
            "type": "poll",
            "poll": {"id": "77", "question": "", "options": [], "total_voter_count": 3},
        },
    )
    (poll,) = seen
    assert isinstance(poll, types.Poll)
    assert poll.total_voter_count == 3


def test_chosen_inline_results():
    app = make_client()
    seen = collect(app, ChosenInlineResultHandler)
    process(
        app,
        {
            "type": "chosen_inline_result",
            "chosen_inline_result": {
                "result_id": "r1",
                "from_user": {"id": 5, "first_name": "Ann"},
                "query": "q",
                "location": {"latitude": 1.0, "longitude": 2.0},
                "inline_message_id": "AgAA",
            },
        },
    )
    (result,) = seen
    assert isinstance(result, types.ChosenInlineResult)
    assert result.from_user.first_name == "Ann"
    assert result.location.latitude == 1.0
    assert result.inline_message_id == "AgAA"


def test_chat_member_updates():
    app = make_client()
    seen = collect(app, ChatMemberUpdatedHandler)
    process(
        app,
        {
            "type": "chat_member_updated",
            "chat_member_updated": {
                "chat": {"id": -1001, "type": "supergroup", "title": "G"},
                "from_user": {"id": 5, "first_name": "Ann"},
                "date": 10,
                "old_chat_member": None,
                "new_chat_member": {"status": "member", "user": {"id": 6, "first_name": "Bo"}},
                "invite_link": {"invite_link": "https://t.me/+x"},
            },
        },
    )
    (updated,) = seen
    assert isinstance(updated, types.ChatMemberUpdated)
    assert updated.chat.title == "G"
    assert updated.chat._client is app
    assert updated.old_chat_member is None
    assert updated.new_chat_member.status == enums.ChatMemberStatus.MEMBER
    assert updated.new_chat_member.user.first_name == "Bo"
    assert updated.invite_link.invite_link == "https://t.me/+x"


def test_chat_join_requests_are_bound():
    app = make_client()
    seen = collect(app, ChatJoinRequestHandler)
    process(
        app,
        {
            "type": "chat_join_request",
            "chat_join_request": {
                "chat": {"id": -1001, "type": "supergroup"},
                "from_user": {"id": 6, "first_name": "Bo"},
                "date": 10,
                "bio": "hi",
                "invite_link": None,
            },
        },
    )
    (request,) = seen
    assert isinstance(request, types.ChatJoinRequest)
    assert request.from_user.id == 6
    assert request.bio == "hi"
    assert request._client is app


def test_new_kinds_do_not_reach_message_handlers():
    app = make_client()
    seen = collect(app, MessageHandler)
    process(app, {"type": "poll", "poll": {"id": "1", "question": "", "options": []}})
    assert seen == []


@pytest.mark.parametrize(
    ("decorator", "handler_cls"),
    [
        ("on_deleted_messages", DeletedMessagesHandler),
        ("on_user_status", UserStatusHandler),
        ("on_poll", PollHandler),
        ("on_chat_member_updated", ChatMemberUpdatedHandler),
        ("on_chat_join_request", ChatJoinRequestHandler),
        ("on_chosen_inline_result", ChosenInlineResultHandler),
    ],
)
def test_decorators_register_on_instances_and_plugins(decorator, handler_cls):
    app = make_client()

    @getattr(app, decorator)(filters.all, group=2)
    async def on_instance(client, update): ...

    (handler,) = app.dispatcher.groups[2]
    assert isinstance(handler, handler_cls)
    assert handler.callback is on_instance

    @getattr(Client, decorator)()
    async def plugin(client, update): ...

    assert plugin.handlers == [(handler_cls, plugin, None, 0)]


def test_the_disconnect_handler_runs_when_the_client_stops():
    from conftest import NativeRecorder

    app = make_client()
    seen = []

    @app.on_disconnect()
    async def disconnected(client):
        seen.append(client)

    assert app.disconnect_handler is disconnected
    assert app.dispatcher.groups == {}
    object.__setattr__(app, "_client", NativeRecorder())
    app.stop()
    assert seen == [app]

    app.remove_handler(DisconnectHandler(disconnected))
    assert app.disconnect_handler is None


def test_a_plugin_disconnect_handler_loads(tmp_path, monkeypatch):
    (tmp_path / "plug").mkdir()
    (tmp_path / "plug" / "bye.py").write_text(
        "from pyrogram import Client\n\n@Client.on_disconnect()\nasync def bye(client):\n    pass\n"
    )
    monkeypatch.syspath_prepend(str(tmp_path))
    app = make_client()
    app.load_plugins({"root": "plug"})
    assert app.disconnect_handler is not None
    assert app.disconnect_handler.__name__ == "bye"
