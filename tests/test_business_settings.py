"""A user account's profile and business settings, past Pyrogram 2.0.106:
birthdays, the personal channel, opening hours, location, intro, greeting
and away messages, quick replies and connected bots."""

from __future__ import annotations

from datetime import datetime

import oxigram
from conftest import NativeRecorder
from oxigram.types import (
    Birthdate,
    BusinessAwayMessageScheduleAlways,
    BusinessAwayMessageScheduleCustom,
    BusinessAwayMessageScheduleOutsideOfOpeningHours,
    BusinessAwayMessageSettings,
    BusinessBotRights,
    BusinessGreetingMessageSettings,
    BusinessIntro,
    BusinessLocation,
    BusinessOpeningHours,
    BusinessOpeningHoursInterval,
    BusinessRecipients,
    Location,
)
from test_message_effects import run


def _client(replies=None):
    app = oxigram.Client("t_business_settings", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies, default=True)
    object.__setattr__(app, "_client", native)
    return app, native


def test_set_birthdate():
    app, native = _client()
    assert run(app.set_birthdate(Birthdate(day=1, month=4, year=1990))) is True
    assert native.last("set_birthdate").args == {"day": 1, "month": 4, "year": 1990}
    run(app.set_birthdate(Birthdate(day=2, month=5)))
    assert native.last("set_birthdate")["year"] is None
    run(app.set_birthdate())
    assert native.last("set_birthdate").args == {"day": None, "month": None, "year": None}


def test_get_birthdays():
    app, _native = _client(
        {
            "get_birthdays": [
                {
                    "v": 1,
                    "user": {"v": 1, "id": 5, "first_name": "Ann"},
                    "birthdate": {"day": 3, "month": 4, "year": None},
                }
            ]
        }
    )
    (contact,) = run(app.get_birthdays())
    assert contact.user.id == 5
    assert contact.user.first_name == "Ann"
    assert (contact.birthdate.day, contact.birthdate.month, contact.birthdate.year) == (3, 4, None)


def test_set_personal_chat():
    app, native = _client()
    assert run(app.set_personal_chat(-1001234567890)) is True
    assert native.last("set_personal_chat")["chat_id"] == -1001234567890
    run(app.set_personal_chat())
    assert native.last("set_personal_chat")["chat_id"] is None


def test_set_business_opening_hours():
    app, native = _client()
    hours = BusinessOpeningHours(
        time_zone_name="Europe/Rome",
        opening_hours=[BusinessOpeningHoursInterval(opening_minute=540, closing_minute=1080)],
    )
    assert run(app.set_business_opening_hours(hours)) is True
    assert native.last("set_business_opening_hours")["opening_hours"] == {
        "time_zone_name": "Europe/Rome",
        "opening_hours": [{"opening_minute": 540, "closing_minute": 1080}],
    }
    run(app.set_business_opening_hours())
    assert native.last("set_business_opening_hours")["opening_hours"] is None


def test_set_business_location():
    app, native = _client()
    location = BusinessLocation(
        address="Via Roma 1", location=Location(latitude=45.5, longitude=9.2)
    )
    assert run(app.set_business_location(location)) is True
    assert native.last("set_business_location").args == {
        "address": "Via Roma 1",
        "latitude": 45.5,
        "longitude": 9.2,
    }
    run(app.set_business_location(BusinessLocation(address="Somewhere")))
    assert native.last("set_business_location")["latitude"] is None
    run(app.set_business_location())
    assert native.last("set_business_location")["address"] is None


def test_set_business_intro():
    app, native = _client()
    assert run(app.set_business_intro(BusinessIntro(title="Hi", message="Ask away"))) is True
    assert native.last("set_business_intro").args == {
        "title": "Hi",
        "message": "Ask away",
        "sticker": None,
    }
    run(app.set_business_intro())
    assert native.last("set_business_intro").args == {
        "title": None,
        "message": None,
        "sticker": None,
    }


def test_set_business_greeting_message():
    app, native = _client()
    settings = BusinessGreetingMessageSettings(
        shortcut_id=3,
        recipients=BusinessRecipients(chat_ids=[5, 6], select_non_contacts=True),
        inactivity_days=14,
    )
    assert run(app.set_business_greeting_message(settings)) is True
    assert native.last("set_business_greeting_message")["settings"] == {
        "shortcut_id": 3,
        "recipients": {
            "chat_ids": [5, 6],
            "excluded_chat_ids": [],
            "select_existing_chats": False,
            "select_new_chats": False,
            "select_contacts": False,
            "select_non_contacts": True,
            "exclude_selected_chats": False,
        },
        "inactivity_days": 14,
    }
    run(app.set_business_greeting_message())
    assert native.last("set_business_greeting_message")["settings"] is None


def test_set_business_away_message():
    app, native = _client()
    recipients = BusinessRecipients(select_new_chats=True)

    def away(schedule):
        settings = BusinessAwayMessageSettings(
            shortcut_id=4, recipients=recipients, schedule=schedule, offline_only=True
        )
        run(app.set_business_away_message(settings))
        return native.last("set_business_away_message")["settings"]

    sent = away(BusinessAwayMessageScheduleAlways())
    assert sent["schedule"] == {"type": "always"}
    assert sent["offline_only"] is True
    assert sent["shortcut_id"] == 4
    assert sent["recipients"]["select_new_chats"] is True
    assert away(BusinessAwayMessageScheduleOutsideOfOpeningHours())["schedule"] == {
        "type": "outside_of_opening_hours"
    }
    custom = BusinessAwayMessageScheduleCustom(
        start_date=datetime.fromtimestamp(1700000000), end_date=datetime.fromtimestamp(1700086400)
    )
    assert away(custom)["schedule"] == {
        "type": "custom",
        "start_date": 1700000000,
        "end_date": 1700086400,
    }
    run(app.set_business_away_message())
    assert native.last("set_business_away_message")["settings"] is None


def _message(message_id, text):
    return {
        "v": 1,
        "id": message_id,
        "text": text,
        "date": 1750000000,
        "chat": {"v": 1, "id": 1, "type": "private", "first_name": "Me"},
    }


def test_quick_replies():
    app, native = _client(
        {
            "get_quick_replies": [
                {
                    "v": 1,
                    "id": 3,
                    "name": "hello",
                    "first_message": _message(9, "Hi there!"),
                    "message_count": 2,
                }
            ],
            "get_quick_reply_messages": [_message(9, "Hi there!"), _message(10, "How can I help?")],
        }
    )
    (shortcut,) = run(app.get_quick_replies())
    assert (shortcut.id, shortcut.name, shortcut.message_count) == (3, "hello", 2)
    assert shortcut.first_message.text == "Hi there!"

    messages = run(app.get_quick_reply_messages(3))
    assert [message.id for message in messages] == [9, 10]
    assert native.last("get_quick_reply_messages").args == {
        "shortcut_id": 3,
        "message_ids": None,
    }
    run(app.get_quick_reply_messages(3, [10]))
    assert native.last("get_quick_reply_messages")["message_ids"] == [10]

    assert run(app.rename_quick_reply(3, "/hi")) is True
    assert native.last("rename_quick_reply").args == {"shortcut_id": 3, "name": "hi"}
    assert run(app.delete_quick_reply(3)) is True
    assert native.last("delete_quick_reply").args == {"shortcut_id": 3}


def test_connected_bots():
    app, native = _client(
        {
            "get_connected_bots": [
                {
                    "v": 1,
                    "bot": {"v": 1, "id": 42, "is_bot": True, "first_name": "Helper"},
                    "recipients": {
                        "chat_ids": [],
                        "excluded_chat_ids": [7],
                        "select_existing_chats": True,
                        "exclude_selected_chats": False,
                    },
                    "rights": {"v": 1, "can_reply": True},
                }
            ]
        }
    )
    (connected,) = run(app.get_connected_bots())
    assert connected.bot.id == 42
    assert connected.recipients.select_existing_chats is True
    assert connected.recipients.excluded_chat_ids == [7]
    assert connected.rights.can_reply is True
    assert connected.rights.can_read_messages is False

    assert run(app.connect_bot(42)) is True
    call = native.last("update_connected_bot")
    assert call["bot_id"] == 42
    assert call["recipients"]["select_existing_chats"] is True
    assert call["recipients"]["select_new_chats"] is True
    assert call["rights"] is None
    assert call["deleted"] is False

    run(
        app.connect_bot(
            42,
            BusinessRecipients(chat_ids=[5], exclude_selected_chats=True),
            BusinessBotRights(can_reply=True),
        )
    )
    call = native.last("update_connected_bot")
    assert call["recipients"]["chat_ids"] == [5]
    assert call["recipients"]["exclude_selected_chats"] is True
    assert call["rights"]["can_reply"] is True
    assert call["rights"]["can_manage_stories"] is False

    assert run(app.disconnect_bot(42)) is True
    assert native.last("update_connected_bot").args == {
        "bot_id": 42,
        "recipients": {},
        "rights": None,
        "deleted": True,
    }
