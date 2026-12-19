"""Send methods without Telegram: argument marshaling of the geo/contact
senders, chat actions, cached media, media groups and reactions against a
mock native client (the wire itself is ``test_live_telegram.py``)."""

from __future__ import annotations

import asyncio
import inspect
import json

import pytest
from conftest import NativeRecorder
from oxigram import Client, types
from oxigram.enums import ChatAction, MessageMediaType

_CANNED_MESSAGE = {
    "v": 1,
    "id": 5,
    "text": "ok",
    "caption": None,
    "date": 1,
    "outgoing": True,
    "service": None,
    "chat": {"v": 1, "id": 111, "type": "private"},
    "from_user": None,
    "sender_chat": None,
    "reply_to_message_id": None,
    "media": False,
    "entities": None,
}


def _client() -> tuple[Client, NativeRecorder]:
    app = Client("t_send", api_id=1, api_hash="h", workers=1)
    # every call answered with a canned reply in the schema the core emits
    native = NativeRecorder(
        {
            "send_media_group": json.dumps([_CANNED_MESSAGE, _CANNED_MESSAGE]),
            "send_chat_action": True,
            "send_reaction": True,
        },
        default=json.dumps(_CANNED_MESSAGE),
    )
    object.__setattr__(app, "_client", native)
    return app, native


def _run(value):
    """Await a coroutine; a method called outside a loop already ran
    synchronously (see `oxigram.sync`) and is its own result."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


# -- geo, contact and dice ----------------------------------------------------------


def test_send_location_marshal():
    app, native = _client()

    message = _run(app.send_location(111, -23.55, -46.65, disable_notification=True))
    assert isinstance(message, types.Message)
    assert native.calls[0].name == "send_location"
    assert native.calls[0].args == {
        "chat_id": 111,
        "latitude": -23.55,
        "longitude": -46.65,
        "disable_notification": True,
        "schedule_date": None,
        "protect_content": False,
        "send_options": None,
        "reply_markup_json": None,
    }
    assert len(native.calls) == 1


def test_send_venue_marshal():
    app, native = _client()

    _run(
        app.send_venue(
            111,
            -23.55,
            -46.65,
            "Venue title",
            "Venue address",
            foursquare_id="4bf5",
            foursquare_type="food/icecream",
        )
    )
    assert len(native.calls) == 1
    assert native.calls[0].name == "send_venue"
    assert native.calls[0].args == {
        "chat_id": 111,
        "latitude": -23.55,
        "longitude": -46.65,
        "title": "Venue title",
        "address": "Venue address",
        "foursquare_id": "4bf5",
        "foursquare_type": "food/icecream",
        "disable_notification": False,
        "schedule_date": None,
        "protect_content": False,
        "send_options": None,
        "reply_markup_json": None,
    }

    # the foursquare optionals default to the empty wire strings
    _run(app.send_venue(111, 1.0, 2.0, "T", "A"))
    assert (native.calls[1]["foursquare_id"], native.calls[1]["foursquare_type"]) == ("", "")


def test_send_contact_marshal():
    app, native = _client()

    _run(app.send_contact(111, "+1-123-456-7890", "Name", last_name="McName"))
    assert len(native.calls) == 1
    assert native.calls[0].name == "send_contact"
    assert native.calls[0].args == {
        "chat_id": 111,
        "phone_number": "+1-123-456-7890",
        "first_name": "Name",
        "last_name": "McName",
        "vcard": None,
        "disable_notification": False,
        "schedule_date": None,
        "protect_content": False,
        "send_options": None,
        "reply_markup_json": None,
    }


def test_send_dice_defaults_to_the_dice_emoji():
    app, native = _client()

    _run(app.send_dice(111))
    assert len(native.calls) == 1
    assert native.calls[0].name == "send_dice"
    assert native.calls[0].args == {
        "chat_id": 111,
        "emoji": "🎲",
        "disable_notification": False,
        "schedule_date": None,
        "protect_content": False,
        "send_options": None,
        "reply_markup_json": None,
    }

    _run(app.send_dice(111, "🎯"))
    assert native.calls[1]["emoji"] == "🎯"


def test_send_sticker_marshal():
    app, native = _client()

    _run(app.send_sticker(111, "sticker.webp", disable_notification=True))
    assert len(native.calls) == 1
    assert native.calls[0].name == "send_sticker"
    assert native.calls[0].args == {
        "chat_id": 111,
        "sticker": "sticker.webp",
        "file_name": None,
        "disable_notification": True,
        "schedule_date": None,
        "protect_content": False,
        "send_options": None,
        "reply_markup_json": None,
        "progress": None,
    }

    # a binary file object uploads as bytes under its own name
    import io

    buf = io.BytesIO(b"webp")
    buf.name = "kitty.webp"
    _run(app.send_sticker(111, buf))
    assert native.calls[1]["sticker"] == b"webp"
    assert native.calls[1]["file_name"] == "kitty.webp"


def test_send_video_note_marshal():
    app, native = _client()

    _run(
        app.send_video_note(
            111,
            b"round",
            duration=7,
            length=25,
            thumb=b"thumb",
        )
    )
    call = native.calls[0]
    assert call.name == "send_video_note"
    assert (call["chat_id"], call["video_note"], call["duration"], call["length"]) == (
        111,
        b"round",
        7,
        25,
    )
    assert call["thumb"] == b"thumb"
    assert call["file_name"] is None  # raw bytes with no .name carry none


def test_send_game_marshal():
    app, native = _client()

    _run(app.send_game(111, "gamename"))
    assert len(native.calls) == 1
    assert native.calls[0].name == "send_game"
    assert native.calls[0].args == {
        "chat_id": 111,
        "game_short_name": "gamename",
        "disable_notification": False,
        "schedule_date": None,
        "protect_content": False,
        "send_options": None,
        "reply_markup_json": None,
    }


def test_send_cached_media_parses_the_caption():
    app, native = _client()

    _run(app.send_cached_media(111, "FID", caption="**bold** cap"))
    call = native.calls[0]
    assert call.name == "send_cached_media"
    assert (call["chat_id"], call["file_id"]) == (111, "FID")
    assert call["caption"] == "bold cap"
    assert json.loads(call["entities_json"]) == [{"type": "bold", "offset": 0, "length": 4}]


def test_send_reaction_marshal():
    app, native = _client()

    assert _run(app.send_reaction(111, 42, "🔥", big=True)) is True
    assert len(native.calls) == 1
    assert native.calls[0].name == "send_reaction"
    call = native.calls[0]
    assert (call["chat_id"], call["message_id"], call["big"]) == (111, 42, True)
    assert json.loads(call["reactions_json"]) == [{"emoji": "🔥"}]
    assert call["add_to_recent"] is False

    # the default emoji retracts the reaction
    _run(app.send_reaction(111, 42))
    assert native.calls[1].name == "send_reaction"
    assert native.calls[1].args == {
        "chat_id": 111,
        "message_id": 42,
        "reactions_json": None,
        "big": False,
        "add_to_recent": False,
    }


def test_send_reaction_takes_custom_emoji_and_lists():
    # past Pyrogram 2.0.106, which took one emoji
    app, native = _client()
    _run(app.send_reaction(111, 42, ["👍", 5368324170671202286], add_to_recent=True))
    call = native.last("send_reaction")
    assert json.loads(call["reactions_json"]) == [
        {"emoji": "👍"},
        {"custom_emoji_id": 5368324170671202286},
    ]
    assert call["add_to_recent"] is True
    _run(app.send_reaction(111, 42, []))
    assert native.last("send_reaction")["reactions_json"] is None


def test_get_available_reactions():
    app, native = _client()
    native.replies["get_available_reactions"] = json.dumps(
        [{"emoji": "👍", "title": "Thumbs Up", "is_premium": False, "is_active": True}]
    )
    (reaction,) = _run(app.get_available_reactions())
    assert isinstance(reaction, types.AvailableReaction)
    assert (reaction.emoji, reaction.title, reaction.is_active) == ("👍", "Thumbs Up", True)


# -- chat actions -------------------------------------------------------------------


def test_send_chat_action_maps_the_enum():
    app, native = _client()

    assert _run(app.send_chat_action(111, ChatAction.TYPING)) is True
    assert len(native.calls) == 1
    assert native.calls[0].name == "send_chat_action"
    assert native.calls[0].args == {"chat_id": 111, "action": "typing"}

    # upload actions go by their plain names; the core adds progress=0
    _run(app.send_chat_action(111, ChatAction.UPLOAD_VIDEO))
    assert native.calls[1].name == "send_chat_action"
    assert native.calls[1].args == {"chat_id": 111, "action": "upload_video"}

    _run(app.send_chat_action(111, ChatAction.CANCEL))
    assert native.calls[2].name == "send_chat_action"
    assert native.calls[2].args == {"chat_id": 111, "action": "cancel"}


def test_send_chat_action_accepts_the_raw_strings():
    """The value ("typing") and the member name ("TYPING") name the same
    action — Pyrogram's enums compare by value."""
    app, native = _client()

    _run(app.send_chat_action(111, "typing"))
    assert native.calls[0].name == "send_chat_action"
    assert native.calls[0].args == {"chat_id": 111, "action": "typing"}

    _run(app.send_chat_action(111, "TYPING"))
    assert native.calls[1].name == "send_chat_action"
    assert native.calls[1].args == {"chat_id": 111, "action": "typing"}

    with pytest.raises(ValueError, match="invalid chat action"):
        _run(app.send_chat_action(111, "flapping"))


# -- media groups ---------------------------------------------------------------------


def test_send_media_group_marshal():
    app, native = _client()

    messages = _run(
        app.send_media_group(
            111,
            [
                types.InputMediaPhoto("photo1.jpg"),
                types.InputMediaPhoto("photo2.jpg", caption="photo **caption**"),
                types.InputMediaVideo("https://example.com/clip.mp4", caption="video caption"),
            ],
            disable_notification=True,
        )
    )
    assert [isinstance(message, types.Message) for message in messages]
    assert len(messages) == 2  # the canned group reply

    call = native.calls[0]
    assert call.name == "send_media_group"
    assert set(call.args) == {
        "chat_id",
        "items",
        "disable_notification",
        "schedule_date",
        "protect_content",
        "send_options",
    }
    assert (call["chat_id"], call["disable_notification"], call["send_options"]) == (
        111,
        True,
        None,
    )
    items = call["items"]
    assert len(items) == 3

    (media, thumb, meta_json) = items[0]
    assert media == "photo1.jpg"
    assert thumb is None
    meta = json.loads(meta_json)
    assert meta["kind"] == "photo"
    assert meta["has_spoiler"] is False
    assert meta["caption"] == ""

    # the second item's caption parsed with the Pyrogram dialect
    (media, thumb, meta_json) = items[1]
    meta = json.loads(meta_json)
    assert meta["caption"] == "photo caption"
    assert json.loads(meta["entities_json"]) == [{"type": "bold", "offset": 6, "length": 7}]

    # the video rides its URL, its caption verbatim (its parse_mode is None:
    # the client default, no dialect markers to parse)
    (media, thumb, meta_json) = items[2]
    assert media == "https://example.com/clip.mp4"
    meta = json.loads(meta_json)
    assert meta["kind"] == "video"
    assert meta["supports_streaming"] is True
    assert meta["caption"] == "video caption"


def test_send_media_group_rejects_the_animation_member():
    """Pyrogram's media groups take photos, videos, audio and documents —
    its sender raises for anything else."""
    app, native = _client()

    with pytest.raises(ValueError, match="not a supported type"):
        _run(
            app.send_media_group(
                111,
                [types.InputMediaAnimation("https://example.com/gif.mp4")],
            )
        )
    assert native.calls == []

    # and so does anything that is not an InputMedia descriptor at all
    with pytest.raises(ValueError, match="not a supported type"):
        _run(app.send_media_group(111, ["photo.jpg"]))
    assert native.calls == []


def test_send_media_group_normalizes_thumbs_and_file_objects():
    import io

    app, native = _client()

    buf = io.BytesIO(b"data")
    buf.name = "clip.mp4"
    _run(
        app.send_media_group(
            111,
            [
                types.InputMediaVideo(
                    buf,
                    thumb=b"thumb",
                    duration=61,
                    width=1280,
                    height=720,
                    supports_streaming=False,
                )
            ],
        )
    )
    (media, thumb, meta_json) = native.calls[0]["items"][0]
    assert media == b"data"
    assert thumb == b"thumb"
    meta = json.loads(meta_json)
    assert meta["file_name"] == "clip.mp4"
    assert (meta["duration"], meta["width"], meta["height"]) == (61, 1280, 720)
    assert meta["supports_streaming"] is False


# -- bound replies ----------------------------------------------------------------------


def _bound_message(app):
    return types.Message._from_dict(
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


def test_message_bound_reply_geo_and_contact():
    app, native = _client()
    message = _bound_message(app)

    _run(message.reply_location(-23.55, -46.65, quote=True))
    assert native.calls[0].name == "send_location"
    assert native.calls[0].args == {
        "chat_id": -100123,
        "latitude": -23.55,
        "longitude": -46.65,
        "disable_notification": False,
        "schedule_date": None,
        "protect_content": False,
        "send_options": '{"reply_to": {"message_id": 9, "message_thread_id": null}}',
        "reply_markup_json": None,
    }

    _run(message.reply_contact("+1-123-456-7890", "Name", quote=True))
    assert native.calls[1].name == "send_contact"
    assert (native.calls[1]["chat_id"], native.calls[1]["phone_number"]) == (
        -100123,
        "+1-123-456-7890",
    )

    _run(message.reply_venue(1.0, 2.0, "T", "A", quote=True))
    assert native.calls[2].name == "send_venue"

    _run(message.reply_sticker("sticker.webp", quote=True))
    assert native.calls[3].name == "send_sticker"
    assert native.calls[3].args == {
        "chat_id": -100123,
        "sticker": "sticker.webp",
        "file_name": None,
        "disable_notification": False,
        "schedule_date": None,
        "protect_content": False,
        "send_options": '{"reply_to": {"message_id": 9, "message_thread_id": null}}',
        "reply_markup_json": None,
        "progress": None,
    }

    _run(message.reply_video_note(b"round", quote=True, duration=7, length=25))
    assert native.calls[4].name == "send_video_note"
    assert (native.calls[4]["duration"], native.calls[4]["length"]) == (7, 25)

    _run(message.reply_game("gamename", quote=True))
    assert native.calls[5].name == "send_game"
    assert native.calls[5].args == {
        "chat_id": -100123,
        "game_short_name": "gamename",
        "disable_notification": False,
        "schedule_date": None,
        "protect_content": False,
        "send_options": '{"reply_to": {"message_id": 9, "message_thread_id": null}}',
        "reply_markup_json": None,
    }


def test_message_bound_reply_cached_media_media_group_and_action():
    app, native = _client()
    message = _bound_message(app)

    _run(message.reply_cached_media("FID", quote=True, caption="**c**"))
    call = native.calls[0]
    assert (call.name, call["chat_id"], call["file_id"]) == ("send_cached_media", -100123, "FID")
    assert call["caption"] == "c"
    assert json.loads(call["entities_json"]) == [{"type": "bold", "offset": 0, "length": 1}]

    _run(
        message.reply_media_group(
            [types.InputMediaPhoto("p1.jpg"), types.InputMediaPhoto("p2.jpg")],
            quote=True,
        )
    )
    call = native.calls[1]
    assert (call.name, call["chat_id"]) == ("send_media_group", -100123)
    assert len(call["items"]) == 2

    assert _run(message.reply_chat_action(ChatAction.UPLOAD_PHOTO)) is True
    assert native.calls[2].name == "send_chat_action"
    assert native.calls[2].args == {"chat_id": -100123, "action": "upload_photo"}


# -- the geo, contact, dice and game types ---------------------------------------------


def test_geo_contact_dice_types_parse_the_schema_dicts():
    location = types.Location._from_dict({"v": 1, "longitude": -46.65, "latitude": -23.55})
    assert location.json() == {"longitude": -46.65, "latitude": -23.55}
    assert types.Location._from_dict(None) is None

    venue = types.Venue._from_dict(
        {
            "v": 1,
            "location": {"v": 1, "longitude": -46.65, "latitude": -23.55},
            "title": "Parks",
            "address": "Downtown",
            "foursquare_id": "4bf5",
            "foursquare_type": "",
        }
    )
    assert isinstance(venue.location, types.Location)
    assert venue.foursquare_id == "4bf5"
    assert venue.json()["location"]["latitude"] == -23.55

    contact = types.Contact._from_dict(
        {
            "v": 1,
            "phone_number": "+1",
            "first_name": "N",
            "last_name": None,
            "user_id": 7,
            "vcard": None,
        }
    )
    assert contact.json() == {
        "phone_number": "+1",
        "first_name": "N",
        "last_name": None,
        "user_id": 7,
        "vcard": None,
    }

    dice = types.Dice._from_dict({"v": 1, "emoji": "🎲", "value": 4})
    assert dice.json() == {"emoji": "🎲", "value": 4}


def test_game_type_parses_the_schema_dict():
    game = types.Game._from_dict(
        {
            "v": 1,
            "id": 77,
            "title": "The Game",
            "short_name": "mygame",
            "description": "play it",
            "photo": {"v": 1, "file_id": "F", "width": 2, "height": 2, "date": 1},
            "animation": {"v": 1, "file_id": "A", "duration": 5, "width": 2, "height": 2},
        }
    )
    assert isinstance(game.photo, types.Photo)
    assert isinstance(game.animation, types.Animation)
    assert game.json()["short_name"] == "mygame"
    assert game.json()["photo"]["file_id"] == "F"

    # a game may carry neither cover nor animation
    bare = types.Game._from_dict(
        {"v": 1, "id": 1, "title": "t", "short_name": "s", "description": "d"}
    )
    assert bare.photo is None and bare.animation is None


def test_message_parses_the_geo_contact_media_fields():
    def message(kind, media_value):
        return types.Message._from_dict(
            None,
            {
                "v": 1,
                "id": 5,
                "text": None,
                "caption": "hi",
                "date": 1,
                "outgoing": True,
                "service": None,
                "chat": {"v": 1, "id": 42, "type": "private"},
                "media": kind,
                kind: media_value,
            },
        )

    located = message("location", {"v": 1, "longitude": 1.0, "latitude": 2.0})
    assert located.media == MessageMediaType.LOCATION
    assert located.location.latitude == 2.0
    assert located.json()["location"]["longitude"] == 1.0

    # the kind flag with an empty typed object: Pyrogram's contract for an
    # empty geo point
    empty = message("location", None)
    assert empty.media == MessageMediaType.LOCATION
    assert empty.location is None

    venued = message("venue", {"location": {"v": 1, "longitude": 1.0, "latitude": 2.0}})
    assert isinstance(venued.venue.location, types.Location)

    contacted = message("contact", {"v": 1, "phone_number": "+1", "first_name": "N"})
    assert contacted.contact.phone_number == "+1"

    diced = message("dice", {"v": 1, "emoji": "🎯", "value": 6})
    assert diced.dice.value == 6

    gamed = message(
        "game",
        {"v": 1, "id": 77, "title": "t", "short_name": "s", "description": "d"},
    )
    assert gamed.game.id == 77
    assert gamed.json()["game"]["id"] == 77


@pytest.mark.parametrize(
    ("method", "args"),
    [
        ("send_message", (111, "hi")),
        ("send_photo", (111, "photo.jpg")),
        ("send_document", (111, "doc.pdf")),
        ("send_dice", (111,)),
        ("send_location", (111, 1.0, 2.0)),
        ("send_cached_media", (111, "FID")),
    ],
)
def test_senders_forward_schedule_date_and_protect_content(method, args):
    from datetime import datetime, timezone

    app, native = _client()
    when = datetime(2030, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
    _run(getattr(app, method)(*args, schedule_date=when, protect_content=True))
    call = native.last(method)
    assert call["schedule_date"] == int(when.timestamp())
    assert call["protect_content"] is True
