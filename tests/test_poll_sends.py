"""Sending polls with the settings past Pyrogram 2.0.106: formatted
questions and options, several correct answers, the newer poll flags and a
description."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.enums import MessageEntityType, ParseMode, PollType
from oxigram.types import InputPollOption, Message, MessageEntity
from test_message_effects import run

SENT = envelope("ok", message_id=50)["message"]

# What a Pyrogram-style send_poll passed to the core before the settings past
# Pyrogram 2.0.106; ``extras``, ``media`` and ``live_videos`` stay None for it.
PYROGRAM_CALL = {
    "chat_id": 111,
    "question": "**Q?**",
    "options": ["*a*", "b"],
    "is_anonymous": False,
    "quiz": True,
    "allows_multiple_answers": False,
    "correct_option_id": 1,
    "solution": "Why",
    "solution_entities": [{"type": "bold", "offset": 0, "length": 3}],
    "open_period": 60,
    "close_date": None,
    "is_closed": False,
    "send_options": None,
    "reply_markup": None,
    "extras": None,
    "media": None,
    "live_videos": None,
}


def _client(cls=oxigram.Client):
    app = cls("t_poll_sends", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=SENT)
    object.__setattr__(app, "_client", native)
    return app, native


@pytest.mark.parametrize("shim", [False, True])
def test_pyrogram_style_polls_send_what_they_did(shim):
    import pyrogram

    app, native = _client(pyrogram.Client if shim else oxigram.Client)
    run(
        app.send_poll(
            111,
            "**Q?**",
            ["*a*", "b"],
            False,
            PollType.QUIZ,
            None,
            1,
            "**Why**",
            open_period=60,
        )
    )
    assert native.last("send_poll").args == PYROGRAM_CALL


def test_formatted_question_and_options():
    app, native = _client()
    custom = MessageEntity(type=MessageEntityType.CUSTOM_EMOJI, offset=0, length=2)
    custom.custom_emoji_id = 5
    run(
        app.send_poll(
            111,
            "<b>Q?</b>",
            ["plain *a*", InputPollOption("**b**"), InputPollOption("👍", text_entities=[custom])],
            question_parse_mode=ParseMode.HTML,
        )
    )
    call = native.last("send_poll").args
    assert call["question"] == "Q?"
    assert call["options"] == ["plain *a*", "b", "👍"]
    extras = call["extras"]
    assert extras["question_entities"][0]["type"] == "bold"
    entities = extras["option_entities"]
    assert entities[0] is None
    assert entities[1][0]["type"] == "bold"
    assert entities[2][0]["type"] == "custom_emoji"


def test_question_entities_send_the_question_verbatim():
    app, native = _client()
    bold = MessageEntity(type=MessageEntityType.BOLD, offset=0, length=2)
    run(app.send_poll(111, "**", ["a", "b"], question_entities=[bold]))
    call = native.last("send_poll").args
    assert call["question"] == "**"
    assert call["extras"] == {"question_entities": [{"type": "bold", "offset": 0, "length": 2}]}


def test_newer_poll_settings():
    app, native = _client()
    run(
        app.send_poll(
            111,
            "Q?",
            ["a", "b", "c"],
            type=PollType.QUIZ,
            correct_option_ids=[0, 2],
            allows_revoting=False,
            shuffle_options=True,
            allow_adding_options=True,
            hide_results_until_closes=True,
            description="__More__",
            members_only=True,
            country_codes=["de", "BR"],
        )
    )
    call = native.last("send_poll").args
    assert call["correct_option_id"] is None
    assert call["extras"] == {
        "correct_option_ids": [0, 2],
        "allows_revoting": False,
        "shuffle_options": True,
        "allow_adding_options": True,
        "hide_results_until_closes": True,
        "description": "More",
        "description_entities": [{"type": "italic", "offset": 0, "length": 4}],
        "members_only": True,
        "country_codes": ["DE", "BR"],
    }
    with pytest.raises(ValueError):
        run(app.send_poll(111, "Q?", ["a"], correct_option_id=0, correct_option_ids=[0]))


def test_reply_poll_passes_the_new_settings_through():
    app, native = _client()
    original = run(Message._parse(app, envelope("hi", message_id=7, chat_type="group")["message"]))
    run(original.reply_poll("Q?", [InputPollOption("**a**"), "b"], shuffle_options=True))
    call = native.last("send_poll").args
    assert call["options"] == ["a", "b"]
    assert call["extras"]["shuffle_options"] is True
    assert call["send_options"]["reply_to"]["message_id"] == 7
