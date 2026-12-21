"""CallbackQuery and InlineQuery built from native schema envelopes."""

from __future__ import annotations

import asyncio

from conftest import NativeRecorder
from oxigram import Client
from oxigram.types import (
    CallbackQuery,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
)


def make_client():
    """A client that is never started — just config and bound-method context."""
    return Client("t_cq", api_id=1, api_hash="h", workers=1)


def callback_envelope(data="pick", chat_id=-100123, message_id=5, query_id="77"):
    return {
        "v": 1,
        "type": "callback_query",
        "callback_query": {
            "v": 1,
            "id": query_id,
            "from_user": {
                "v": 1,
                "id": 222,
                "is_bot": False,
                "is_self": False,
                "first_name": "Alice",
                "last_name": None,
                "username": "alice",
            },
            "chat": {
                "v": 1,
                "id": chat_id,
                "type": "supergroup",
                "title": "Chat",
                "username": "chat",
            },
            "message_id": message_id,
            "data": data,
        },
    }


def inline_envelope(query="what is 2+2", query_id="88"):
    return {
        "v": 1,
        "type": "inline_query",
        "inline_query": {
            "v": 1,
            "id": query_id,
            "from_user": {
                "v": 1,
                "id": 222,
                "is_bot": False,
                "is_self": False,
                "first_name": "Alice",
                "last_name": None,
                "username": "alice",
                "language_code": "en",
            },
            "query": query,
            "offset": "",
        },
    }


def test_callback_query_parses():
    app = make_client()
    cq = CallbackQuery._from_dict(app, callback_envelope()["callback_query"])
    assert isinstance(cq, CallbackQuery)
    assert cq.id == "77"
    assert cq.data == "pick"
    assert cq.from_user.id == 222
    assert cq.chat.type is not None
    assert cq.message.chat.id == -100123
    assert cq.message.id == 5


def test_inline_query_parses():
    app = make_client()
    iq = InlineQuery._from_dict(app, inline_envelope()["inline_query"])
    assert isinstance(iq, InlineQuery)
    assert iq.query == "what is 2+2"
    assert iq.from_user.language_code == "en"


def test_inline_article_text_is_parsed_client_side():

    from oxigram.enums import ParseMode

    app = make_client()
    native = NativeRecorder()
    app._client = native

    results = [
        InlineQueryResultArticle(
            title="T", id="r1", input_message_content=InputTextMessageContent("**hi** there")
        ),
        InlineQueryResultArticle(
            title="U",
            input_message_content=InputTextMessageContent(
                "&lt;b&gt;x&lt;/b&gt;", parse_mode=ParseMode.HTML, disable_web_page_preview=True
            ),
        ),
    ]
    app.answer_inline_query("5", results)

    call = native.calls[0]
    assert call.name == "answer_inline_query"
    payload = call["results"]
    assert payload[0]["id"] == "r1"
    assert payload[0]["kind"] == "result"
    assert payload[0]["type"] == "article"
    first = payload[0]["send_message"]
    assert first["kind"] == "text"
    assert first["message"] == "hi there"
    assert first["entities"] == [{"type": "bold", "offset": 0, "length": 2}]
    # escaped markup stays literal text: nothing downstream re-parses it
    second = payload[1]["send_message"]
    assert second["message"] == "<b>x</b>"
    assert second["entities"] is None
    assert second["no_webpage"] is True
    assert "parse_mode" not in second
    # an id is generated when none is given
    assert payload[1]["id"]


def test_callback_query_keeps_binary_data_and_inline_ids():
    payload = callback_envelope()["callback_query"]
    del payload["data"]
    payload.update(
        data_b64="_wA",
        message_id=None,
        chat=None,
        inline_message_id="AgAAABXNWwcAAAAA1v________8",
        chat_instance="-5",
    )
    cq = CallbackQuery._from_dict(make_client(), payload)
    assert cq.data == b"\xff\x00"
    assert cq.inline_message_id == "AgAAABXNWwcAAAAA1v________8"
    assert cq.chat_instance == "-5"


def test_answers_use_pyrogram_parameter_names():

    from conftest import NativeRecorder

    app = make_client()
    native = NativeRecorder()
    app._client = native

    cq = CallbackQuery._from_dict(app, callback_envelope()["callback_query"])
    cq.answer("done", show_alert=True)
    assert native.last("answer_callback_query")["query_id"] == 77
    assert native.last("answer_callback_query")["show_alert"] is True

    iq = InlineQuery._from_dict(app, inline_envelope()["inline_query"])
    iq.answer([], is_gallery=True)
    call = native.last("answer_inline_query")
    assert (call["query_id"], call["cache_time"], call["is_gallery"]) == (88, 300, True)


def test_queries_are_updates_with_propagation_control():
    import pytest
    from oxigram import ContinuePropagation, StopPropagation
    from oxigram.types import Update

    app = make_client()
    queries = [
        CallbackQuery._from_dict(app, callback_envelope()["callback_query"]),
        InlineQuery._from_dict(app, inline_envelope()["inline_query"]),
    ]
    for query in queries:
        assert isinstance(query, Update)
        assert query.matches is None
        with pytest.raises(StopPropagation):
            query.stop_propagation()
        with pytest.raises(ContinuePropagation):
            query.continue_propagation()


def _answer(results):

    app = make_client()
    native = NativeRecorder()
    app._client = native
    app.answer_inline_query("5", results)
    return native.calls[0]["results"]


def test_media_results_send_their_media_with_a_parsed_caption():
    from oxigram.types import (
        InlineKeyboardButton,
        InlineKeyboardMarkup,
        InlineQueryResultAnimation,
        InlineQueryResultPhoto,
    )

    markup = InlineKeyboardMarkup([[InlineKeyboardButton("go", url="https://x")]])
    photo, gif = _answer(
        [
            InlineQueryResultPhoto(
                "https://x/p.jpg",
                photo_width=10,
                photo_height=20,
                caption="**c**",
                reply_markup=markup,
            ),
            InlineQueryResultAnimation("https://x/a.gif", thumb_url="https://x/t.jpg"),
        ]
    )
    assert photo["type"] == "photo"
    assert photo["content"]["attributes"] == [{"kind": "image_size", "w": 10, "h": 20}]
    # without a thumb_url the photo is its own thumbnail
    assert photo["thumb"] == photo["content"]
    assert photo["send_message"]["kind"] == "auto"
    assert photo["send_message"]["message"] == "c"
    assert photo["send_message"]["entities"][0]["type"] == "bold"
    assert photo["send_message"]["reply_markup"]["type"] == "inline"
    assert gif["type"] == "gif"
    assert gif["content"]["mime_type"] == "image/gif"
    assert gif["thumb"]["url"] == "https://x/t.jpg"


def test_location_venue_contact_and_cached_results():
    from oxigram.types import (
        InlineQueryResultCachedDocument,
        InlineQueryResultCachedPhoto,
        InlineQueryResultCachedSticker,
        InlineQueryResultContact,
        InlineQueryResultLocation,
        InlineQueryResultVenue,
    )

    location, venue, contact, photo, document, sticker = _answer(
        [
            InlineQueryResultLocation("Here", 1.5, 2.5, live_period=60),
            InlineQueryResultVenue("V", "Addr", 1.0, 2.0, google_place_id="g1"),
            InlineQueryResultContact("+1", "Ann"),
            InlineQueryResultCachedPhoto("PHOTO_ID", caption="c"),
            InlineQueryResultCachedDocument("DOC_ID", "Doc"),
            InlineQueryResultCachedSticker("STICKER_ID"),
        ]
    )
    assert location["send_message"]["kind"] == "geo"
    assert location["send_message"]["period"] == 60
    assert venue["send_message"]["provider"] == "google"
    assert venue["send_message"]["venue_id"] == "g1"
    assert contact["title"] == "Ann"
    assert contact["send_message"]["kind"] == "contact"
    assert (photo["kind"], photo["file_id"]) == ("photo", "PHOTO_ID")
    assert (document["kind"], document["type"], document["title"]) == ("document", "file", "Doc")
    assert sticker["type"] == "sticker"
    assert sticker["send_message"]["message"] == ""


def test_input_message_content_replaces_the_media():
    from oxigram.types import InlineQueryResultPhoto, InputTextMessageContent

    (photo,) = _answer(
        [
            InlineQueryResultPhoto(
                "https://x/p.jpg", input_message_content=InputTextMessageContent("t")
            )
        ]
    )
    assert photo["send_message"]["kind"] == "text"
    assert photo["send_message"]["message"] == "t"


def test_game_results_send_the_game():
    from oxigram.types import (
        CallbackGame,
        InlineKeyboardButton,
        InlineKeyboardMarkup,
        InlineQueryResultGame,
    )

    markup = InlineKeyboardMarkup([[InlineKeyboardButton("Play", callback_game=CallbackGame())]])
    (game,) = _answer([InlineQueryResultGame("tetris", id="g1", reply_markup=markup)])
    assert (game["kind"], game["id"], game["short_name"]) == ("game", "g1", "tetris")
    assert game["send_message"]["kind"] == "game"
    assert game["send_message"]["reply_markup"]["type"] == "inline"


def test_location_venue_and_contact_message_contents():
    from oxigram.types import (
        InlineKeyboardButton,
        InlineKeyboardMarkup,
        InlineQueryResultArticle,
        InputContactMessageContent,
        InputLocationMessageContent,
        InputVenueMessageContent,
    )

    markup = InlineKeyboardMarkup([[InlineKeyboardButton("Go", callback_data="go")]])
    location, venue, contact = _answer(
        [
            InlineQueryResultArticle(
                "Here",
                InputLocationMessageContent(1.5, 2.5, horizontal_accuracy=29.6, live_period=60),
                reply_markup=markup,
            ),
            InlineQueryResultArticle(
                "Cafe", InputVenueMessageContent(1.0, 2.0, "Cafe", "Main St", foursquare_id="f1")
            ),
            InlineQueryResultArticle("Ann", InputContactMessageContent("+1", "Ann")),
        ]
    )
    geo = location["send_message"]
    assert (geo["kind"], geo["latitude"], geo["longitude"]) == ("geo", 1.5, 2.5)
    assert (geo["accuracy_radius"], geo["period"], geo["heading"]) == (30, 60, None)
    assert geo["reply_markup"]["type"] == "inline"
    assert venue["send_message"] == {
        "kind": "venue",
        "latitude": 1.0,
        "longitude": 2.0,
        "title": "Cafe",
        "address": "Main St",
        "provider": "foursquare",
        "venue_id": "f1",
        "venue_type": "",
        "reply_markup": None,
    }
    assert contact["send_message"] == {
        "kind": "contact",
        "phone_number": "+1",
        "first_name": "Ann",
        "last_name": "",
        "vcard": "",
        "reply_markup": None,
    }


def test_callback_query_message_is_cached_fetched_or_a_stub():

    from oxigram.dispatcher import Dispatcher

    fetched = {
        "v": 1,
        "id": 7,
        "chat": {"v": 1, "id": 5, "type": "private"},
        "text": "pick one",
    }
    app = Client("t_cbq", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"get_messages": [fetched]})
    object.__setattr__(app, "_client", native)
    query = {
        "type": "callback_query",
        "callback_query": {
            "id": "1",
            "from_user": {"id": 5},
            "chat": {"id": 5, "type": "private"},
            "message_id": 7,
            "data": "x",
        },
    }

    parsed, _ = asyncio.run(Dispatcher._parse(app, query))
    assert parsed.message.text == "pick one"
    assert native.last("get_messages") is not None

    # now cached: no second fetch
    calls = len(native.calls)
    parsed, _ = asyncio.run(Dispatcher._parse(app, query))
    assert parsed.message.text == "pick one"
    assert len(native.calls) == calls

    def gone(_params):
        raise RuntimeError("no such message")

    native.replies["get_messages"] = gone
    query["callback_query"]["message_id"] = 8
    parsed, _ = asyncio.run(Dispatcher._parse(app, query))
    assert (parsed.message.id, parsed.message.chat.id, parsed.message.text) == (8, 5, None)
