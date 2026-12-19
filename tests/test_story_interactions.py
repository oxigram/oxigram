"""Story reactions, viewer and reactor lists, view counts and reports
against a mock native client."""

from __future__ import annotations

import asyncio
import inspect
import json

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.types import ReportResult, Story, StoryInteraction

ME = 42
USER = {"v": 1, "id": 7, "is_bot": False, "first_name": "Bob"}


def run(value):
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client(**replies):
    app = oxigram.Client("t_story_interactions", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


@pytest.mark.parametrize(
    ("reaction", "sent"),
    [("🔥", {"emoji": "🔥"}), (5, {"custom_emoji_id": 5}), (None, None)],
)
def test_send_story_reaction(reaction, sent):
    app, native = _client()
    assert run(app.send_story_reaction(ME, 3, reaction)) is True
    call = native.last("send_story_reaction")
    assert (call["story_id"], call["add_to_recent"]) == (3, True)
    assert (json.loads(call["reaction_json"]) if call["reaction_json"] else None) == sent


def test_bound_react():
    app, native = _client()
    story = Story._parse(app, {"id": 3, "chat": {"v": 1, "id": ME, "type": "private"}})
    run(story.react("👍"))
    assert native.last("send_story_reaction")["chat_id"] == ME


def interaction(kind="view", **extra):
    return {"v": 1, "type": kind, "user": USER, "date": 7, "reaction": {"emoji": "🔥"}, **extra}


def test_get_story_viewers_pages_by_offset():
    pages = [
        {"count": 3, "interactions": [interaction(), interaction()], "next_offset": "a"},
        {
            "count": 3,
            "interactions": [
                interaction(
                    "forward",
                    user=None,
                    message={
                        "v": 1,
                        "id": 9,
                        "text": "fwd",
                        "chat": {"v": 1, "id": -1009, "type": "channel"},
                    },
                )
            ],
            "next_offset": None,
        },
    ]
    app, native = _client(get_story_views_page=lambda params: json.dumps(pages.pop(0)))

    async def collect():
        return [v async for v in app.get_story_viewers(ME, 3, query="bo", only_contacts=True)]

    viewers = asyncio.run(collect())
    assert [v.type for v in viewers] == ["view", "view", "forward"]
    assert isinstance(viewers[0], StoryInteraction)
    assert viewers[0].user.id == 7 and viewers[0].reaction.emoji == "🔥"
    assert viewers[2].message.text == "fwd"
    calls = [c for c in native.calls if c.name == "get_story_views_page"]
    assert [c["offset"] for c in calls] == ["", "a"]
    assert (calls[0]["query"], calls[0]["only_contacts"]) == ("bo", True)


def test_get_story_reactions_filters_one_reaction():
    page = {"count": 1, "interactions": [interaction("reaction")], "next_offset": None}
    app, native = _client(get_story_reactions_page=json.dumps(page))

    async def collect():
        return [r async for r in app.get_story_reactions(-1009, 3, reaction="🔥", limit=5)]

    assert [r.type for r in asyncio.run(collect())] == ["reaction"]
    call = native.last("get_story_reactions_page")
    assert (json.loads(call["reaction_json"]), call["offset"], call["limit"]) == (
        {"emoji": "🔥"},
        None,
        5,
    )


def test_views_counts_and_increment():
    views = [{"views_count": 4, "forwards_count": 1, "reactions": [{"emoji": "👍", "count": 2}]}]
    app, native = _client(get_stories_views=json.dumps(views), increment_story_views=True)
    (counted,) = run(app.get_stories_views(ME, 3))
    assert counted.views_count == 4 and counted.reactions[0].count == 2
    assert native.last("get_stories_views")["story_ids"] == [3]
    assert run(app.increment_story_views(ME, [3, 4])) is True
    assert native.last("increment_story_views")["story_ids"] == [3, 4]


def test_report_stories_steps():
    replies = [
        {"type": "choose_option", "title": "Why?", "options": [{"text": "Spam", "option": [1]}]},
        {"type": "reported"},
    ]
    app, native = _client(report_stories=lambda params: json.dumps(replies.pop(0)))
    first = run(app.report_stories(ME, 3))
    assert isinstance(first, ReportResult) and first.type == "choose_option"
    assert first.options is not None and first.options[0].option == b"\x01"
    done = run(app.report_stories(ME, 3, option=first.options[0].option))
    assert done.type == "reported"
    assert native.last("report_stories").args == {
        "chat_id": ME,
        "story_ids": [3],
        "option": b"\x01",
        "message": "",
    }
