"""User-account and contact methods, the profile fields of User and Chat,
and User's bound methods, against a mock native client."""

from __future__ import annotations

import asyncio
import inspect
import json

import pytest
from conftest import NativeRecorder
from oxigram import Client, enums, types


def _client(**replies) -> tuple[Client, NativeRecorder]:
    app = Client("t_users", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(value):
    """Await a coroutine; a method called outside a loop already ran
    synchronously (see `oxigram.sync`) and is its own result."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


PHOTO = {
    "small_file_id": "AQADAgADS",
    "small_photo_unique_id": "U",
    "big_file_id": "AQADAgADB",
    "big_photo_unique_id": "U",
}
USER = {
    "v": 1,
    "id": 5,
    "first_name": "Ann",
    "is_contact": True,
    "is_premium": True,
    "is_scam": False,
    "phone_number": "123",
    "status": "online",
    "next_offline_date": 100,
    "emoji_status": {"custom_emoji_id": 9, "until_date": None},
    "photo": PHOTO,
    "restrictions": [{"platform": "ios", "reason": "r", "text": "t"}],
}


def test_users_carry_pyrogram_profile_fields():
    user = types.User._from_dict(USER)
    assert user.is_contact is True
    assert user.is_premium is True
    assert user.phone_number == "123"
    assert user.status == enums.UserStatus.ONLINE
    assert user.next_offline_date.timestamp() == 100
    assert isinstance(user.emoji_status, types.EmojiStatus)
    assert user.emoji_status.custom_emoji_id == 9
    assert isinstance(user.photo, types.ChatPhoto)
    assert user.photo.big_file_id == "AQADAgADB"
    (restriction,) = user.restrictions
    assert isinstance(restriction, types.Restriction)
    assert restriction.platform == "ios"


def test_chats_carry_pyrogram_profile_fields():
    chat = types.Chat._from_dict(
        {
            "id": -1001,
            "type": "supergroup",
            "is_verified": True,
            "is_creator": True,
            "photo": PHOTO,
            "permissions": {"can_send_messages": True, "until_date": 0},
            "members_count": 3,
        }
    )
    assert chat.is_verified is True
    assert chat.is_creator is True
    assert chat.photo.small_file_id == "AQADAgADS"
    assert chat.permissions.can_send_messages is True
    assert chat.permissions.can_send_polls is False


def test_user_bound_methods_reach_the_client():
    app, native = _client(block_user=True, set_chats_folder=None, get_common_chats="[]")
    message = types.Message._from_dict(
        app, {"id": 1, "chat": {"id": 5, "type": "private"}, "from_user": USER}
    )
    user = message.from_user
    assert run(user.block()) is True
    assert native.last("block_user").args == {"user_id": 5, "blocked": True}
    assert run(user.unblock()) is True
    assert native.last("block_user")["blocked"] is False
    assert run(user.archive()) is True
    assert native.last("set_chats_folder").args == {"chat_ids": [5], "folder_id": 1}
    assert run(user.unarchive()) is True
    assert run(user.get_common_chats()) == []
    with pytest.raises(ConnectionError):
        run(types.User(id=1).block())


def test_profile_setters():
    app, native = _client(set_profile_photo=True, delete_profile_photos=True, set_emoji_status=None)
    assert run(app.set_username(None)) is True
    assert native.last("set_username").args == {"username": ""}
    assert run(app.update_profile(bio="hi")) is True
    assert native.last("update_profile").args == {
        "first_name": None,
        "last_name": None,
        "bio": "hi",
    }
    assert run(app.set_profile_photo(photo=b"jpg")) is True
    assert native.last("set_profile_photo").args == {"photo": b"jpg", "video": None}
    assert run(app.delete_profile_photos("P1")) is True
    assert native.last("delete_profile_photos").args == {"photo_ids": ["P1"]}
    assert run(app.set_emoji_status(types.EmojiStatus(custom_emoji_id=9))) is True
    assert native.last("set_emoji_status").args == {"custom_emoji_id": 9, "until_date": None}
    run(app.set_emoji_status())
    assert native.last("set_emoji_status")["custom_emoji_id"] is None


def test_profile_getters():
    app, _ = _client(
        get_common_chats=json.dumps([{"v": 1, "id": -1001, "type": "supergroup", "title": "G"}]),
        get_default_emoji_statuses=json.dumps([{"custom_emoji_id": 1, "until_date": None}]),
        get_chat_photos_count=4,
    )
    (chat,) = run(app.get_common_chats(5))
    assert chat.title == "G"
    (status,) = run(app.get_default_emoji_statuses())
    assert status.custom_emoji_id == 1
    assert run(app.get_chat_photos_count(5)) == 4


def test_user_photos_page_by_offset():
    photo = {"file_id": "P", "file_unique_id": "U", "width": 1, "height": 1, "date": 1}
    pages = iter([[photo, photo], [photo], []])
    app, native = _client(get_user_photos=lambda _: json.dumps({"count": 3, "photos": next(pages)}))

    async def collect():
        return [p async for p in app.get_chat_photos(5)]

    photos = run(collect())
    assert len(photos) == 3
    assert isinstance(photos[0], types.Photo)
    calls = [c for c in native.calls if c.name == "get_user_photos"]
    assert [c["offset"] for c in calls] == [0, 2, 3]


def test_contacts():
    app, native = _client(
        add_contact=json.dumps(USER),
        delete_contacts=json.dumps([USER]),
        get_contacts=json.dumps([USER, USER]),
    )
    added = run(app.add_contact(5, "Ann", phone_number="123"))
    assert added.first_name == "Ann"
    assert native.last("add_contact").args == {
        "user_id": 5,
        "first_name": "Ann",
        "last_name": "",
        "phone_number": "123",
        "share_phone_number": False,
    }
    assert run(app.delete_contacts(5)).id == 5
    assert [u.id for u in run(app.delete_contacts([5]))] == [5]
    native.replies["delete_contacts"] = "[]"
    assert run(app.delete_contacts(5)) is None
    assert len(run(app.get_contacts())) == 2
    assert run(app.get_contacts_count()) == 2


def test_import_contacts_goes_through_raw():
    from oxigram import raw

    app, _ = _client()
    sent = []

    async def invoke(query):
        sent.append(query)
        return "imported"

    object.__setattr__(app, "invoke", invoke)
    contact = types.InputPhoneContact("123", "Ann")
    assert isinstance(contact, raw.types.InputPhoneContact)
    assert contact.phone == "+123"
    assert run(app.import_contacts([contact])) == "imported"
    assert sent[0].contacts == [contact]
