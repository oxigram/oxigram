"""Reading messages past Pyrogram 2.0.106: read dates, reactors,
translations, transcriptions, fact checks and the post search."""

from __future__ import annotations

import asyncio
from datetime import datetime

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.types import (
    Chat,
    FactCheck,
    Message,
    MessageEntity,
    MessageReactor,
    TranscribedAudio,
    TranslatedText,
    User,
)
from test_message_effects import run

CHANNEL = {"v": 1, "id": -1001234567890, "type": "channel", "title": "News"}


def _client(replies=None):
    app = oxigram.Client("t_reading", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies or {})
    object.__setattr__(app, "_client", native)
    return app, native


def _post(message_id: int, date: int = 1750000000, chat_id: int = -1001234567890) -> dict:
    return envelope(
        "#news", chat_id=chat_id, chat_type="channel", message_id=message_id, date=date
    )["message"]


def test_get_message_read_date():
    app, native = _client({"get_message_read_date": 1750000000})
    read = run(app.get_message_read_date(42, 7))
    assert read == datetime.fromtimestamp(1750000000)
    assert native.last("get_message_read_date").args == {"chat_id": 42, "message_id": 7}


def test_get_message_reactors_pages_by_offset():
    reactor = {
        "v": 1,
        "user": {"v": 1, "id": 42, "first_name": "Alice"},
        "chat": None,
        "reaction": {"emoji": "👍"},
        "date": 100,
        "is_big": True,
        "is_outgoing": False,
    }
    anonymous = {**reactor, "user": None, "chat": CHANNEL, "reaction": {"custom_emoji_id": 9}}
    pages = {
        None: {"count": 3, "reactors": [reactor, anonymous], "next_offset": "n"},
        "n": {"count": 3, "reactors": [reactor], "next_offset": None},
    }
    app, native = _client({"get_message_reactors": lambda args: pages[args["offset"]]})

    async def collect(**kwargs):
        return [r async for r in app.get_message_reactors(-100, 5, **kwargs)]

    reactors = asyncio.run(collect())
    assert len(reactors) == 3 and all(isinstance(r, MessageReactor) for r in reactors)
    first, second, _ = reactors
    assert isinstance(first.user, User) and first.chat is None
    assert (first.reaction.emoji, first.is_big, first.is_unread) == ("👍", True, False)
    assert isinstance(second.chat, Chat) and second.user is None
    assert second.reaction.custom_emoji_id == 9
    assert native.calls[0].args == {
        "chat_id": -100,
        "message_id": 5,
        "reaction": None,
        "offset": None,
        "limit": 100,
    }
    native.calls.clear()
    assert len(asyncio.run(collect(reaction="👍", limit=1))) == 1
    assert native.calls[0]["reaction"] == {"emoji": "👍"} and native.calls[0]["limit"] == 1


def test_translate_text():
    app, native = _client({"translate_text": {"text": "Hello", "entities": None}})
    translated = run(app.translate_text("**Olá**", "en", tone="formal"))
    assert isinstance(translated, TranslatedText) and translated.text == "Hello"
    call = native.last("translate_text")
    assert (call["text"], call["to_language_code"], call["tone"]) == ("Olá", "en", "formal")
    assert call["entities"][0]["type"] == "bold"


def test_translate_message_text():
    reply = [
        {"text": "Hi", "entities": [{"type": "bold", "offset": 0, "length": 2}]},
        {"text": "Bye", "entities": None},
    ]
    app, native = _client({"translate_messages": reply})
    translated = run(app.translate_message_text(-100, 5, "en"))
    assert isinstance(translated, TranslatedText) and translated.text == "Hi"
    assert isinstance(translated.entities[0], MessageEntity)
    assert native.last("translate_messages").args == {
        "chat_id": -100,
        "message_ids": [5],
        "to_language_code": "en",
        "tone": None,
    }
    both = run(app.translate_message_text(-100, [5, 6], "en"))
    assert [text.text for text in both] == ["Hi", "Bye"]
    assert native.last("translate_messages")["message_ids"] == [5, 6]


def test_transcribe_audio():
    app, native = _client(
        {
            "transcribe_audio": {
                "transcription_id": "77",
                "text": "hello",
                "is_pending": True,
                "trial_remains_num": 2,
                "trial_remains_until_date": 500,
            }
        }
    )
    result = run(app.transcribe_audio(-100, 5))
    assert isinstance(result, TranscribedAudio)
    assert (result.transcription_id, result.text, result.is_pending) == ("77", "hello", True)
    assert result.trial_remains_num == 2 and result.trial_remains_until_date is not None
    assert native.last("transcribe_audio").args == {"chat_id": -100, "message_id": 5}


def test_fact_checks():
    check = {"v": 1, "text": "Context", "entities": None, "country": "DE"}
    app, native = _client({"get_fact_checks": [check, None]})
    first, second = run(app.get_fact_checks(-100, [5, 6]))
    assert isinstance(first, FactCheck) and (first.text, first.country) == ("Context", "DE")
    assert second is None
    assert native.last("get_fact_checks").args == {"chat_id": -100, "message_ids": [5, 6]}


@pytest.mark.parametrize("cls", [oxigram.Client, pyrogram.Client])
def test_messages_carry_their_fact_check(cls):
    app = cls("t_reading_fc", api_id=1, api_hash="h", workers=1)
    data = envelope(
        "claim", fact_check={"v": 1, "text": "Context", "entities": None, "country": "DE"}
    )["message"]
    message = Message._from_dict(app, data)
    assert isinstance(message.fact_check, FactCheck)
    assert (message.fact_check.text, message.fact_check.country) == ("Context", "DE")
    assert Message._from_dict(app, envelope("plain")["message"]).fact_check is None


def test_search_posts_pages_by_rate():
    pages = [
        {"count": 3, "messages": [_post(9, 300), _post(8, 200)], "next_rate": 1234},
        {"count": 3, "messages": [_post(7, 100, chat_id=-1005)], "next_rate": None},
        {"count": 3, "messages": [], "next_rate": None},
    ]
    app, native = _client({"search_posts": lambda args: pages.pop(0)})

    async def collect(*args, **kwargs):
        return [m async for m in app.search_posts(*args, **kwargs)]

    posts = asyncio.run(collect("#news"))
    assert [post.id for post in posts] == [9, 8, 7]
    first, second, third = native.calls
    assert first.args == {
        "hashtag": "news",
        "query": None,
        "offset_rate": 0,
        "offset_chat_id": None,
        "offset_id": 0,
        "limit": 100,
    }
    assert (second["offset_rate"], second["offset_chat_id"], second["offset_id"]) == (
        1234,
        -1001234567890,
        8,
    )
    assert (third["offset_rate"], third["offset_chat_id"]) == (100, -1005)

    native.calls.clear()
    pages.append({"count": 1, "messages": [_post(1)], "next_rate": None})
    assert len(asyncio.run(collect(query="oxigram", limit=1))) == 1
    assert native.calls[0]["query"] == "oxigram" and native.calls[0]["hashtag"] is None

    with pytest.raises(ValueError):
        asyncio.run(collect())
