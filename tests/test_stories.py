"""Stories (past Pyrogram 2.0.106): the methods against a mock native
client, stories shared in messages and story updates, and the shims'
Pyrogram 2.0.106 view of story messages."""

from __future__ import annotations

import asyncio
import inspect
import json

import oxigram
import pytest
from conftest import NativeRecorder, envelope
from oxigram import enums, filters
from oxigram.handlers import StoryHandler
from oxigram.types import InputMediaAudio, InputMediaPhoto, InputMediaVideo, Message, Story

ME = 42


def story_dict(story_id=3, caption="hello", **extra):
    return {
        "v": 1,
        "id": story_id,
        "chat": {"v": 1, "id": ME, "type": "private", "first_name": "Alice"},
        "date": 100,
        "expire_date": 86500,
        "caption": caption,
        "entities": [{"type": "bold", "offset": 0, "length": 5}] if caption else None,
        "media": "photo",
        "photo": {"file_id": "F", "file_unique_id": "U", "width": 2, "height": 2, "date": 1},
        "is_pinned": True,
        "is_public": True,
        "views": {
            "views_count": 9,
            "forwards_count": 1,
            "reactions": [{"emoji": "🔥", "count": 2}],
        },
        **extra,
    }


def page(*stories):
    return json.dumps({"count": len(stories), "stories": list(stories)})


def run(value):
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client(cls=oxigram.Client, **replies):
    app = cls("t_stories", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def test_send_story_posts_the_media_with_its_audience():
    app, native = _client(send_story=json.dumps(story_dict()))
    story = run(
        app.send_story(
            ME,
            InputMediaPhoto(b"\x89PNG", caption="**hello**"),
            period=6 * 3600,
            privacy=enums.StoryPrivacy.CONTACTS,
            disallowed_users=[7],
            protect_content=True,
        )
    )
    call = native.last("send_story")
    assert call["chat_id"] == ME
    assert call["media"] == b"\x89PNG"
    meta = json.loads(call["meta_json"])
    assert (meta["kind"], meta["caption"]) == ("photo", "hello")
    assert json.loads(meta["entities_json"])[0]["type"] == "bold"
    assert json.loads(call["privacy_json"]) == {
        "kind": "contacts",
        "allowed_users": [],
        "disallowed_users": [7],
    }
    assert (call["period"], call["pinned"], call["protect_content"]) == (21600, True, True)
    assert isinstance(story, Story)
    assert story.caption == "hello" and story.caption.html == "<b>hello</b>"
    assert story.media is enums.MessageMediaType.PHOTO and story.photo is not None
    assert story.views is not None and story.views.reactions[0].count == 2


def test_send_story_caption_replaces_the_media_caption():
    app, native = _client(send_story=json.dumps(story_dict()))
    run(app.send_story(ME, InputMediaVideo("clip.mp4", caption="old"), caption="new"))
    meta = json.loads(native.last("send_story")["meta_json"])
    assert (meta["kind"], meta["caption"]) == ("video", "new")


def test_stories_are_photos_or_videos_with_an_audience():
    app, _ = _client()
    with pytest.raises(ValueError):
        run(app.send_story(ME, InputMediaAudio("song.mp3")))
    with pytest.raises(ValueError):
        run(app.send_story(ME, InputMediaPhoto(b"x"), privacy=enums.StoryPrivacy.SELECTED_USERS))


def test_edit_story_sends_only_what_changes():
    app, native = _client(edit_story=json.dumps(story_dict(caption="new")))
    story = run(app.edit_story(ME, 3, caption="new"))
    call = native.last("edit_story")
    assert (call["story_id"], call["caption"], call["media"]) == (3, "new", None)
    assert call["privacy_json"] is None
    assert story.caption == "new"

    run(app.edit_story(ME, 3, privacy=enums.StoryPrivacy.CLOSE_FRIENDS))
    call = native.last("edit_story")
    assert call["caption"] is None
    assert json.loads(call["privacy_json"])["kind"] == "close_friends"


@pytest.mark.parametrize(
    ("method", "native", "extra"),
    [
        ("delete_stories", "delete_stories", {}),
        ("pin_stories", "toggle_stories_pinned", {"pinned": True}),
        ("unpin_stories", "toggle_stories_pinned", {"pinned": False}),
    ],
)
def test_story_list_actions(method, native, extra):
    app, recorder = _client(**{native: [3, 4]})
    assert run(getattr(app, method)(ME, [3, 4])) == [3, 4]
    assert recorder.last(native).args == {"chat_id": ME, "story_ids": [3, 4], **extra}
    run(getattr(app, method)(ME, 3))
    assert recorder.last(native)["story_ids"] == [3]


def test_get_stories_single_and_many():
    app, native = _client(
        get_stories_by_id=page(story_dict(3), {"v": 1, "id": 4, "chat": None, "is_deleted": True})
    )
    stories = run(app.get_stories(ME, [3, 4]))
    assert [s.is_deleted for s in stories] == [None, True]
    single = run(app.get_stories(ME, 3))
    assert isinstance(single, Story) and native.last("get_stories_by_id")["story_ids"] == [3]


def test_get_chat_stories():
    app, native = _client(
        get_peer_stories=json.dumps({"max_read_id": 0, "stories": [story_dict(3)]})
    )
    assert [s.id for s in run(app.get_chat_stories(ME))] == [3]
    assert native.last("get_peer_stories")["chat_id"] == ME


@pytest.mark.parametrize(
    ("method", "archive"), [("get_pinned_stories", False), ("get_stories_archive", True)]
)
def test_story_lists_page_before_the_last_story(method, archive):
    pages = [page(story_dict(9), story_dict(7)), page(story_dict(5)), page()]
    app, native = _client(get_stories_page=lambda params: pages.pop(0))

    async def collect():
        return [story async for story in getattr(app, method)(ME)]

    assert [s.id for s in asyncio.run(collect())] == [9, 7, 5]
    calls = [c for c in native.calls if c.name == "get_stories_page"]
    assert [(c["archive"], c["offset_id"]) for c in calls] == [
        (archive, 0),
        (archive, 7),
        (archive, 5),
    ]


def test_read_stories_and_links():
    app, native = _client(read_stories=[3], export_story_link="https://t.me/alice/s/3")
    assert run(app.read_stories(ME)) == [3]
    assert native.last("read_stories")["max_id"] == (1 << 31) - 1
    assert run(app.export_story_link(ME, 3)) == "https://t.me/alice/s/3"


def test_bound_story_methods():
    app, native = _client(delete_stories=[3], export_story_link="link")
    story = Story._parse(app, story_dict(3))
    assert run(story.delete()) is True
    assert native.last("delete_stories").args == {"chat_id": ME, "story_ids": [3]}
    assert run(story.export_link()) == "link"


def story_message():
    data = envelope("", chat_id=ME)["message"]
    data.update(text=None, caption=None, media="story", story=story_dict())
    return data


def test_messages_share_stories():
    app, _ = _client()
    message = Message._from_dict(app, story_message())
    assert message.media is enums.MessageMediaType.STORY
    assert isinstance(message.story, Story) and message.story.id == 3
    assert asyncio.run(filters.story(app, message))
    assert asyncio.run(filters.media(app, message))


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_shim_clients_see_story_messages_as_pyrogram_did(shim):
    """Pyrogram 2.0.106 had no story media: `media` stays None there and
    the media filter does not match."""
    import importlib

    module = importlib.import_module(shim)
    app, _ = _client(module.Client)
    message = Message._from_dict(app, story_message())
    assert message.media is None
    assert not asyncio.run(module.filters.media(app, message))
    assert not hasattr(module.filters, "story")

    # a story message's (rare) body stays text, as without the media
    data = story_message()
    data["caption"] = "look"
    message = Message._from_dict(app, data)
    assert (message.text, message.caption) == ("look", None)


def test_story_updates_reach_on_story():
    app = oxigram.Client("t_stories", api_id=1, api_hash="h", workers=1)
    seen = []

    @app.on_story()
    async def on_story(client, story):
        seen.append(story)

    asyncio.run(app.dispatcher._process({"v": 1, "type": "story", "story": story_dict(6)}))
    (story,) = seen
    assert isinstance(story, Story) and story.id == 6 and story.chat.id == ME
    assert isinstance(app.dispatcher.groups[0][0], StoryHandler)
