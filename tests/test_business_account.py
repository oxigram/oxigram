"""Managing a business account past Pyrogram 2.0.106: reading and deleting
its messages, its profile, gift settings, Stars and gifts, and its stories,
each through the bot's business connection."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.types import (
    AcceptedGiftTypes,
    InputMediaPhoto,
    InputProfilePhotoAnimated,
    InputProfilePhotoStatic,
    OwnedGifts,
    StarAmount,
    Story,
)
from test_message_effects import run
from test_stories import story_dict

BC = "bc1"
OWNER = 42
CONNECTION = {
    "v": 1,
    "id": BC,
    "user": {"v": 1, "id": OWNER, "first_name": "Ann"},
    "user_chat_id": OWNER,
    "date": 1,
}


def _client(replies=None):
    app = oxigram.Client("t_business_account", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"get_business_connection": CONNECTION, **(replies or {})})
    object.__setattr__(app, "_client", native)
    return app, native


def test_read_and_delete_business_messages():
    app, native = _client({"read_business_message": True, "delete_business_messages": True})
    assert run(app.read_business_message(BC, 7, 99)) is True
    assert native.last("read_business_message").args == {
        "business_connection_id": BC,
        "chat_id": 7,
        "message_id": 99,
    }
    assert run(app.delete_business_messages(BC, [1, 2])) is True
    assert native.last("delete_business_messages").args == {
        "business_connection_id": BC,
        "message_ids": [1, 2],
    }
    run(app.delete_business_messages(BC, 3))
    assert native.last("delete_business_messages").args["message_ids"] == [3]


def test_profile_edits():
    app, native = _client(
        {
            "set_business_account_name": True,
            "set_business_account_username": True,
            "set_business_account_bio": True,
        }
    )
    assert run(app.set_business_account_name(BC, "Ann"))
    assert native.last("set_business_account_name").args == {
        "business_connection_id": BC,
        "first_name": "Ann",
        "last_name": "",
    }
    assert run(app.set_business_account_username(BC, "@ann_shop"))
    assert native.last("set_business_account_username").args["username"] == "ann_shop"
    run(app.set_business_account_username(BC))
    assert native.last("set_business_account_username").args["username"] == ""
    assert run(app.set_business_account_bio(BC, "Open 9 to 5"))
    assert native.last("set_business_account_bio").args["bio"] == "Open 9 to 5"


def test_profile_photos():
    app, native = _client(
        {
            "set_business_account_profile_photo": True,
            "remove_business_account_profile_photo": True,
        }
    )
    assert run(app.set_business_account_profile_photo(BC, InputProfilePhotoStatic(b"jpeg")))
    call = native.last("set_business_account_profile_photo").args
    assert (call["photo"], call["video"], call["is_public"]) == (b"jpeg", None, False)
    run(
        app.set_business_account_profile_photo(
            BC, InputProfilePhotoAnimated(b"mp4", main_frame_timestamp=1.5), is_public=True
        )
    )
    call = native.last("set_business_account_profile_photo").args
    assert (call["photo"], call["video"]) == (None, b"mp4")
    assert (call["main_frame_timestamp"], call["is_public"]) == (1.5, True)
    with pytest.raises(TypeError):
        run(app.set_business_account_profile_photo(BC, "photo.jpg"))  # type: ignore[arg-type]

    assert run(app.remove_business_account_profile_photo(BC, is_public=True))
    assert native.last("remove_business_account_profile_photo").args == {
        "business_connection_id": BC,
        "is_public": True,
    }


def test_gift_settings_and_stars():
    app, native = _client(
        {
            "set_business_account_gift_settings": True,
            "get_my_star_balance": {"amount": 30, "nanostar_amount": None},
            "transfer_business_account_stars": True,
        }
    )
    accepted = AcceptedGiftTypes(
        unlimited_gifts=True,
        limited_gifts=False,
        unique_gifts=True,
        premium_subscription=False,
        gifts_from_channels=True,
    )
    assert run(app.set_business_account_gift_settings(BC, True, accepted))
    call = native.last("set_business_account_gift_settings").args
    assert call["show_gift_button"] is True
    assert call["accepted_gift_types"] == {
        "unlimited_gifts": True,
        "limited_gifts": False,
        "unique_gifts": True,
        "premium_subscription": False,
        "gifts_from_channels": True,
    }

    balance = run(app.get_business_account_star_balance(BC))
    assert isinstance(balance, StarAmount) and balance.amount == 30
    assert native.last("get_my_star_balance").args == {"business_connection_id": BC}

    assert run(app.transfer_business_account_stars(BC, 25))
    assert native.last("transfer_business_account_stars").args == {
        "business_connection_id": BC,
        "star_count": 25,
    }


def test_business_account_gifts():
    page = {"total_count": 0, "gifts": [], "next_offset": None}
    app, native = _client(
        {
            "get_owned_gifts": page,
            "convert_gift_to_stars": True,
            "delete_business_account_gift": True,
            "upgrade_gift": True,
            "transfer_gift": True,
        }
    )
    result = run(app.get_business_account_gifts(BC, exclude_saved=True, limit=10))
    assert isinstance(result, OwnedGifts)
    call = native.last("get_owned_gifts").args
    assert (call["chat_id"], call["business_connection_id"], call["limit"]) == (None, BC, 10)
    assert call["filters"]["exclude_saved"] is True
    assert call["filters"]["exclude_unsaved"] is False

    assert run(app.convert_gift_to_stars(BC, "77"))
    assert native.last("convert_gift_to_stars").args == {
        "business_connection_id": BC,
        "owned_gift_id": "77",
    }
    assert run(app.delete_business_account_gift(BC, "78"))
    assert native.last("delete_business_account_gift").args["owned_gift_id"] == "78"
    assert run(app.upgrade_gift(BC, "77", keep_original_details=True, star_count=25))
    assert native.last("upgrade_gift").args == {
        "business_connection_id": BC,
        "owned_gift_id": "77",
        "keep_original_details": True,
        "star_count": 25,
    }
    assert run(app.transfer_gift(BC, "79", 7))
    assert native.last("transfer_gift").args == {
        "business_connection_id": BC,
        "owned_gift_id": "79",
        "new_owner_chat_id": 7,
        "star_count": None,
    }


def test_business_stories():
    app, native = _client(
        {"send_story": story_dict(5), "edit_story": story_dict(5), "delete_stories": [5]}
    )
    story = run(
        app.post_story(BC, InputMediaPhoto("F"), 86400, caption="hi", post_to_chat_page=True)
    )
    assert isinstance(story, Story) and story.id == 5
    assert native.last("get_business_connection").args == {"business_connection_id": BC}
    call = native.last("send_story").args
    assert (call["chat_id"], call["period"], call["pinned"]) == (OWNER, 86400, True)
    assert call["protect_content"] is False
    assert call["privacy"]["kind"] == "public"
    assert call["meta"]["caption"] == "hi"

    native.calls.clear()
    run(app.edit_story(OWNER, 5, caption="new", business_connection_id=BC))
    assert [c.name for c in native.calls] == ["get_business_connection", "edit_story"]
    assert native.last("edit_story").args["chat_id"] == OWNER

    assert run(app.delete_story(BC, 5)) is True
    call = native.last("delete_stories").args
    assert (call["story_ids"], call["business_connection_id"]) == ([5], BC)


def test_a_connection_without_an_account_is_refused():
    app, _ = _client({"get_business_connection": {**CONNECTION, "user": None}})
    with pytest.raises(ValueError):
        run(app.post_story(BC, InputMediaPhoto("F"), 86400))
