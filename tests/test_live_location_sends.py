"""Live locations past Pyrogram 2.0.106: send_location's live_period,
heading, proximity alert and accuracy, and moving or stopping a live
location."""

from __future__ import annotations

import oxigram
import pyrogram
from conftest import NativeRecorder, envelope
from oxigram import types
from oxigram.types import Message
from test_message_effects import run

SENT = envelope("ok", message_id=50)["message"]
KEYBOARD = types.InlineKeyboardMarkup([[types.InlineKeyboardButton("A", callback_data="a")]])


def _client(cls=oxigram.Client):
    app = cls("t_live_location_sends", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=SENT)
    object.__setattr__(app, "_client", native)
    return app, native


def test_pyrogram_style_locations_send_what_they_did():
    app, native = _client(pyrogram.Client)
    run(app.send_location(111, 1.5, 2.5, disable_notification=True))
    assert native.last("send_location").args == {
        "chat_id": 111,
        "latitude": 1.5,
        "longitude": 2.5,
        "send_options": {"disable_notification": True},
        "reply_markup": None,
        "horizontal_accuracy": None,
        "live_period": None,
        "heading": None,
        "proximity_alert_radius": None,
    }


def test_live_locations_carry_how_they_move():
    app, native = _client()
    run(
        app.send_location(
            111,
            1.5,
            2.5,
            horizontal_accuracy=20.0,
            live_period=900,
            heading=90,
            proximity_alert_radius=100,
        )
    )
    call = native.last("send_location")
    assert (call["horizontal_accuracy"], call["live_period"]) == (20.0, 900)
    assert (call["heading"], call["proximity_alert_radius"]) == (90, 100)


def test_bound_replies_send_live_locations():
    app, native = _client()
    message = Message._from_dict(app, envelope("hi", message_id=7)["message"])
    run(message.reply_location(1.0, 2.0, live_period=60))
    assert native.last("send_location")["live_period"] == 60


def test_moving_a_live_location():
    app, native = _client()
    edited = run(app.edit_message_live_location(111, 7, 1.5, 2.5, heading=45))
    assert isinstance(edited, Message)
    assert native.last("edit_message_live_location").args == {
        "chat_id": 111,
        "message_id": 7,
        "latitude": 1.5,
        "longitude": 2.5,
        "horizontal_accuracy": None,
        "live_period": None,
        "heading": 45,
        "proximity_alert_radius": None,
        "reply_markup": None,
        "business_connection_id": None,
    }
    run(
        app.edit_message_live_location(
            111,
            7,
            1.5,
            2.5,
            live_period=0x7FFFFFFF,
            horizontal_accuracy=5.0,
            proximity_alert_radius=10,
            reply_markup=KEYBOARD,
            business_connection_id="bc",
        )
    )
    call = native.last("edit_message_live_location")
    assert (call["live_period"], call["horizontal_accuracy"]) == (0x7FFFFFFF, 5.0)
    assert call["proximity_alert_radius"] == 10
    assert call["reply_markup"] is not None
    assert call["business_connection_id"] == "bc"


def test_stopping_a_live_location():
    app, native = _client()
    stopped = run(app.stop_message_live_location(111, 7))
    assert isinstance(stopped, Message)
    assert native.last("stop_message_live_location").args == {
        "chat_id": 111,
        "message_id": 7,
        "reply_markup": None,
        "business_connection_id": None,
    }
    run(app.stop_message_live_location(111, 7, KEYBOARD, business_connection_id="bc"))
    call = native.last("stop_message_live_location")
    assert call["reply_markup"] is not None
    assert call["business_connection_id"] == "bc"
