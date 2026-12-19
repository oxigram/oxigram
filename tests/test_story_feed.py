"""The story list, hiding, stealth mode, posting quotas, pinned-to-top
stories and story search against a mock native client."""

from __future__ import annotations

import asyncio
import inspect
import json

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.types import ChatStories, StealthMode

ME = 42
CHAT = {"v": 1, "id": 7, "type": "private", "first_name": "Bob"}


def run(value):
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client(**replies):
    app = oxigram.Client("t_story_feed", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def story(story_id, **extra):
    return {"v": 1, "id": story_id, "chat": CHAT, **extra}


def test_get_all_stories_follows_the_state():
    pages = [
        {
            "state": "s1",
            "has_more": True,
            "count": 2,
            "chats": [{"chat": CHAT, "max_read_id": 1, "stories": [story(3)]}],
        },
        {
            "state": "s2",
            "has_more": False,
            "count": 2,
            "chats": [{"chat": CHAT, "max_read_id": None, "stories": [story(4)]}],
        },
    ]
    app, native = _client(get_all_stories_page=lambda params: json.dumps(pages.pop(0)))

    async def collect():
        return [chat async for chat in app.get_all_stories(hidden=True)]

    chats = asyncio.run(collect())
    assert all(isinstance(chat, ChatStories) for chat in chats)
    assert [chat.stories[0].id for chat in chats] == [3, 4]
    assert chats[0].max_read_id == 1 and chats[0].chat.id == 7
    calls = [c for c in native.calls if c.name == "get_all_stories_page"]
    assert [(c["hidden"], c["next"], c["state"]) for c in calls] == [
        (True, False, None),
        (True, True, "s1"),
    ]


@pytest.mark.parametrize(
    ("method", "args", "native", "native_args"),
    [
        ("hide_chat_stories", (7,), "toggle_peer_stories_hidden", {"chat_id": 7, "hidden": True}),
        ("show_chat_stories", (7,), "toggle_peer_stories_hidden", {"chat_id": 7, "hidden": False}),
        ("hide_all_stories", (), "toggle_all_stories_hidden", {"hidden": True}),
        ("show_all_stories", (), "toggle_all_stories_hidden", {"hidden": False}),
        (
            "pin_stories_to_top",
            (ME, [4, 3]),
            "toggle_stories_pinned_to_top",
            {"chat_id": ME, "story_ids": [4, 3]},
        ),
    ],
)
def test_visibility_toggles(method, args, native, native_args):
    app, recorder = _client(**{native: True})
    assert run(getattr(app, method)(*args)) is True
    assert recorder.last(native).args == native_args


def test_stealth_mode_quota_and_chats():
    app, native = _client(
        activate_stealth_mode=json.dumps({"active_until_date": 100, "cooldown_until_date": 200}),
        can_send_story=2,
        get_chats_to_send_stories=json.dumps([{"v": 1, "id": -1009, "type": "channel"}]),
        get_stories_max_ids=[5, None],
    )
    mode = run(app.activate_stealth_mode(past=False))
    assert isinstance(mode, StealthMode) and mode.active_until_date is not None
    assert native.last("activate_stealth_mode").args == {"past": False, "future": True}
    app.me = oxigram.types.User(id=ME)
    assert run(app.can_send_story()) == 2
    assert native.last("can_send_story")["chat_id"] == ME
    assert [chat.id for chat in run(app.get_chats_to_send_stories())] == [-1009]
    assert run(app.get_stories_max_ids([7, 8])) == [5, None]
    assert native.last("get_stories_max_ids")["chat_ids"] == [7, 8]


def test_search_stories_pages_by_offset():
    pages = [
        {"count": 2, "stories": [story(3)], "next_offset": "n"},
        {"count": 2, "stories": [story(4)], "next_offset": None},
    ]
    app, native = _client(search_stories_page=lambda params: json.dumps(pages.pop(0)))

    async def collect():
        return [s async for s in app.search_stories("#cats")]

    assert [s.id for s in asyncio.run(collect())] == [3, 4]
    calls = [c for c in native.calls if c.name == "search_stories_page"]
    assert [(c["hashtag"], c["chat_id"], c["offset"]) for c in calls] == [
        ("#cats", None, ""),
        ("#cats", None, "n"),
    ]
