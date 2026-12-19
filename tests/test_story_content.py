"""Story areas, music and reposts against a mock native client."""

from __future__ import annotations

import asyncio
import inspect
import json

import oxigram
from conftest import NativeRecorder
from oxigram.types import (
    Audio,
    InputMediaPhoto,
    Story,
    StoryAreaChannelPost,
    StoryAreaLink,
    StoryAreaLocation,
    StoryAreaPosition,
    StoryAreaSuggestedReaction,
    StoryAreaVenue,
    StoryAreaWeather,
)

ME = 42
CHAT = {"v": 1, "id": ME, "type": "private", "first_name": "Alice"}
PHOTO = {"file_id": "PHOTO", "file_unique_id": "U", "width": 2, "height": 2, "date": 1}


def run(value):
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client(**replies):
    app = oxigram.Client("t_story_content", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def story(story_id=3, **extra):
    return {"v": 1, "id": story_id, "chat": CHAT, "media": "photo", "photo": PHOTO, **extra}


AT = StoryAreaPosition(50, 40, 20, 10, rotation=15)


def test_send_story_with_areas_music_and_albums():
    app, native = _client(send_story=json.dumps(story()))
    run(
        app.send_story(
            ME,
            InputMediaPhoto(b"x"),
            areas=[
                StoryAreaLink(AT, "https://example.org"),
                StoryAreaSuggestedReaction(AT, "❤", is_dark=True),
                StoryAreaChannelPost(AT, -1009, 5),
                StoryAreaVenue(AT, query_id=1, result_id="r"),
                StoryAreaWeather(AT, "☀", 21.5, 0xFFFFAA00),
            ],
            music="AUDIO_FILE_ID",
            album_ids=[2],
        )
    )
    call = native.last("send_story")
    areas = json.loads(call["areas_json"])
    assert [area["type"] for area in areas] == [
        "link",
        "suggested_reaction",
        "channel_post",
        "venue",
        "weather",
    ]
    assert areas[0]["position"] == {
        "x": 50,
        "y": 40,
        "width": 20,
        "height": 10,
        "rotation": 15,
        "corner_radius": None,
    }
    assert areas[1]["reaction"] == {"emoji": "❤"}
    assert (areas[2]["chat_id"], areas[2]["message_id"]) == (-1009, 5)
    assert (areas[3]["query_id"], areas[3]["result_id"]) == (1, "r")
    assert (call["music_file_id"], call["album_ids"]) == ("AUDIO_FILE_ID", [2])
    assert call["forward_from_chat_id"] is None


def test_edit_story_areas_and_music_object():
    app, native = _client(edit_story=json.dumps(story()))
    audio = Audio(file_id="AUDIO", file_unique_id="U", duration=3)
    run(app.edit_story(ME, 3, areas=[], music=audio))
    call = native.last("edit_story")
    assert (call["areas_json"], call["music_file_id"]) == ("[]", "AUDIO")
    run(app.edit_story(ME, 3, caption="x"))
    assert native.last("edit_story")["areas_json"] is None


def test_received_stories_carry_areas_music_and_albums():
    data = story(
        areas=[
            {
                "type": "location",
                "position": AT._to_dict(),
                "latitude": 1.5,
                "longitude": 2.5,
                "address": {"country_code": "BR", "state": None, "city": "SP", "street": None},
            },
            {"type": "unique_gift", "position": AT._to_dict(), "slug": "gift-1"},
            {"type": "something_new", "position": AT._to_dict()},
        ],
        music={"file_id": "AUDIO", "file_unique_id": "U", "duration": 3, "title": "Song"},
        album_ids=[2],
    )
    parsed = Story._parse(None, data)
    assert parsed.areas is not None and len(parsed.areas) == 2
    location = parsed.areas[0]
    assert isinstance(location, StoryAreaLocation)
    assert location.address is not None and location.address.city == "SP"
    assert location.position.rotation == 15
    assert parsed.music is not None and parsed.music.title == "Song"
    assert parsed.album_ids == [2]


def test_repost_story_credits_the_original():
    original = story(5, caption="orig", entities=None)
    app, native = _client(
        get_stories_by_id=json.dumps({"count": 1, "stories": [original]}),
        send_story=json.dumps(story(9)),
    )
    reposted = run(app.repost_story(ME, 7, 5))
    assert reposted.id == 9
    call = native.last("send_story")
    assert call["media"] == "PHOTO"
    assert json.loads(call["meta_json"])["caption"] == "orig"
    assert (call["forward_from_chat_id"], call["forward_from_story_id"]) == (7, 5)
    assert call["forward_modified"] is False

    run(app.repost_story(ME, 7, 5, caption="mine"))
    call = native.last("send_story")
    assert json.loads(call["meta_json"])["caption"] == "mine"
    assert call["forward_modified"] is True


def test_forward_story_shares_it_as_a_message():
    sent = {
        "v": 1,
        "id": 50,
        "chat": {"v": 1, "id": -1009, "type": "supergroup", "title": "Team"},
        "media": "story",
        "story": story(5),
    }
    app, native = _client(send_story_message=json.dumps(sent))
    message = run(app.forward_story(-1009, 7, 5, message_thread_id=10))
    assert message.story is not None and message.story.id == 5
    call = native.last("send_story_message")
    assert (call["chat_id"], call["from_chat_id"], call["story_id"]) == (-1009, 7, 5)
    assert json.loads(call["send_options"])["reply_to"]["message_thread_id"] == 10

    bound = Story._parse(app, story(5))
    run(bound.forward(-1009))
    assert native.last("send_story_message")["from_chat_id"] == ME


ALBUM = {"album_id": 2, "title": "Trips", "icon_photo": PHOTO, "icon_video": None}


def test_story_albums():
    app, native = _client(
        create_story_album=json.dumps(ALBUM),
        update_story_album=json.dumps({**ALBUM, "title": "Travel"}),
        delete_story_album=True,
        reorder_story_albums=True,
        get_story_albums=json.dumps([ALBUM]),
    )
    album = run(app.create_story_album(ME, "Trips", [3, 4]))
    assert (album.album_id, album.title) == (2, "Trips")
    assert album.icon_photo is not None
    assert native.last("create_story_album")["story_ids"] == [3, 4]

    renamed = run(app.edit_story_album(ME, 2, title="Travel", add_story_ids=[5]))
    assert renamed.title == "Travel"
    call = native.last("update_story_album")
    assert (call["add_story_ids"], call["delete_story_ids"], call["order"]) == ([5], None, None)

    assert run(app.delete_story_album(ME, 2)) is True
    assert run(app.reorder_story_albums(ME, [3, 2])) is True
    assert native.last("reorder_story_albums")["album_ids"] == [3, 2]
    assert [a.album_id for a in run(app.get_story_albums(ME))] == [2]


def test_get_album_stories_pages_by_position():
    pages = [
        json.dumps({"count": 3, "stories": [story(3), story(4)]}),
        json.dumps({"count": 3, "stories": [story(5)]}),
        json.dumps({"count": 3, "stories": []}),
    ]
    app, native = _client(get_album_stories_page=lambda params: pages.pop(0))

    async def collect():
        return [s async for s in app.get_album_stories(ME, 2)]

    assert [s.id for s in asyncio.run(collect())] == [3, 4, 5]
    calls = [c for c in native.calls if c.name == "get_album_stories_page"]
    assert [c["offset"] for c in calls] == [0, 2, 3]
