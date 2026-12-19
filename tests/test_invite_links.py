"""Invite links, joiners and join requests against a mock native client."""

from __future__ import annotations

import asyncio
import inspect
import json
from datetime import datetime

import pytest
from conftest import NativeRecorder
from oxigram import Client, types


def _client(**replies) -> tuple[Client, NativeRecorder]:
    app = Client("t_invites", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(value):
    """Await a coroutine; a method called outside a loop already ran
    synchronously (see `oxigram.sync`) and is its own result."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _link(url="https://t.me/+abc", date=100, **fields):
    return {
        "v": 1,
        "invite_link": url,
        "date": date,
        "is_primary": False,
        "is_revoked": False,
        "creator": {"v": 1, "id": 7, "first_name": "Ann"},
        "name": "team",
        "creates_join_request": False,
        "member_limit": 5,
        "member_count": 2,
        **fields,
    }


def _joiner(user_id, date=100, **fields):
    return {"v": 1, "user": {"v": 1, "id": user_id, "first_name": "U"}, "date": date, **fields}


def test_create_edit_revoke_and_get_links():
    app, native = _client(
        create_chat_invite_link=json.dumps(_link()),
        edit_chat_invite_link=json.dumps(_link(is_revoked=True)),
        get_chat_invite_link=json.dumps(_link()),
    )
    expire = datetime.fromtimestamp(5000)
    link = run(app.create_chat_invite_link(-1001, "team", expire, 5, True))
    assert isinstance(link, types.ChatInviteLink)
    assert link.invite_link == "https://t.me/+abc"
    assert link.creator.first_name == "Ann"
    assert link.date == datetime.fromtimestamp(100)
    assert native.last("create_chat_invite_link").args == {
        "chat_id": -1001,
        "name": "team",
        "expire_date": 5000,
        "member_limit": 5,
        "creates_join_request": True,
    }

    run(app.edit_chat_invite_link(-1001, "https://t.me/+abc", member_limit=9))
    call = native.last("edit_chat_invite_link")
    assert call["member_limit"] == 9
    assert call["creates_join_request"] is None
    assert call["revoked"] is False

    revoked = run(app.revoke_chat_invite_link(-1001, "https://t.me/+abc"))
    assert revoked.is_revoked is True
    assert native.last("edit_chat_invite_link")["revoked"] is True

    assert run(app.get_chat_invite_link(-1001, "https://t.me/+abc")).name == "team"


def test_export_and_delete():
    app, native = _client(
        export_chat_invite_link="https://t.me/+new",
        delete_chat_invite_link=True,
        delete_chat_admin_invite_links=True,
    )
    assert run(app.export_chat_invite_link(-1001)) == "https://t.me/+new"
    assert run(app.delete_chat_invite_link(-1001, "https://t.me/+old")) is True
    assert run(app.delete_chat_admin_invite_links(-1001, 7)) is True
    assert native.last("delete_chat_admin_invite_links").args == {
        "chat_id": -1001,
        "admin_id": 7,
    }


def test_admin_links_page_after_the_last_link():
    pages = iter(
        [
            {"count": 3, "invite_links": [_link("a", 300), _link("b", 200)]},
            {"count": 3, "invite_links": [_link("c", 100)]},
            {"count": 3, "invite_links": []},
        ]
    )
    app, native = _client(get_chat_admin_invite_links=lambda _: json.dumps(next(pages)))

    async def collect():
        return [link.invite_link async for link in app.get_chat_admin_invite_links(-1001, 7)]

    assert run(collect()) == ["a", "b", "c"]
    calls = [c for c in native.calls if c.name == "get_chat_admin_invite_links"]
    assert calls[0]["offset_date"] is None
    assert calls[0]["offset_link"] is None
    assert calls[1]["offset_date"] == 200
    assert calls[1]["offset_link"] == "b"

    app, native = _client(get_chat_admin_invite_links=json.dumps({"count": 4, "invite_links": []}))
    assert run(app.get_chat_admin_invite_links_count(-1001, 7, revoked=True)) == 4
    assert native.last("get_chat_admin_invite_links")["revoked"] is True
    assert native.last("get_chat_admin_invite_links")["limit"] == 1


def test_admins_with_invite_links():
    admins = [
        {"v": 1, "admin": {"v": 1, "id": 7, "first_name": "Ann"}, "chat_invite_links_count": 3}
    ]
    app, _ = _client(get_chat_admins_with_invite_links=json.dumps(admins))
    (admin,) = run(app.get_chat_admins_with_invite_links(-1001))
    assert isinstance(admin, types.ChatAdminWithInviteLinks)
    assert admin.admin.id == 7
    assert admin.chat_invite_links_count == 3


def test_joiners_and_join_requests_page_after_the_last_joiner():
    pages = iter(
        [
            {"count": 3, "joiners": [_joiner(1, 300), _joiner(2, 200, pending=True)]},
            {"count": 3, "joiners": [_joiner(3, 100)]},
            {"count": 3, "joiners": []},
        ]
    )
    app, native = _client(get_chat_invite_importers=lambda _: json.dumps(next(pages)))

    async def joiners():
        return [j.user.id async for j in app.get_chat_invite_link_joiners(-1001, "L")]

    assert run(joiners()) == [1, 2, 3]
    calls = [c for c in native.calls if c.name == "get_chat_invite_importers"]
    assert calls[0].args == {
        "chat_id": -1001,
        "invite_link": "L",
        "requested": False,
        "query": None,
        "limit": 100,
        "offset_date": 0,
        "offset_user": None,
    }
    assert (calls[1]["offset_date"], calls[1]["offset_user"]) == (200, 2)

    app, native = _client(
        get_chat_invite_importers=json.dumps({"count": 1, "joiners": [_joiner(9)]})
    )

    async def requests():
        return [j async for j in app.get_chat_join_requests(-1001, limit=1, query="bo")]

    (request,) = run(requests())
    assert request.user.id == 9
    assert native.last("get_chat_invite_importers")["requested"] is True
    assert native.last("get_chat_invite_importers")["query"] == "bo"

    assert run(app.get_chat_invite_link_joiners_count(-1001, "L")) == 1
    assert native.last("get_chat_invite_importers")["limit"] == 1


@pytest.mark.parametrize(
    ("method", "args", "native", "native_args"),
    [
        (
            "approve_chat_join_request",
            (-1001, 5),
            "hide_chat_join_request",
            {"chat_id": -1001, "user_id": 5, "approved": True},
        ),
        (
            "decline_chat_join_request",
            (-1001, 5),
            "hide_chat_join_request",
            {"chat_id": -1001, "user_id": 5, "approved": False},
        ),
        (
            "approve_all_chat_join_requests",
            (-1001,),
            "hide_all_chat_join_requests",
            {"chat_id": -1001, "approved": True, "invite_link": None},
        ),
        (
            "decline_all_chat_join_requests",
            (-1001, "L"),
            "hide_all_chat_join_requests",
            {"chat_id": -1001, "approved": False, "invite_link": "L"},
        ),
    ],
)
def test_join_request_decisions(method, args, native, native_args):
    app, recorder = _client()
    assert run(getattr(app, method)(*args)) is True
    assert recorder.last(native).args == native_args


def test_chat_join_request_bound_methods():
    app, native = _client()
    request = types.ChatJoinRequest(
        chat=types.Chat(id=-1001, type="supergroup"),
        from_user=types.User(id=5, first_name="U"),
        client=app,
    )
    assert run(request.approve()) is True
    assert native.last("hide_chat_join_request")["approved"] is True
    assert run(request.decline()) is True
    assert native.last("hide_chat_join_request")["approved"] is False
