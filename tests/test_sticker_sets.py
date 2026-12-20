"""Sticker sets past Pyrogram 2.0.106: reading a set, uploading sticker
files, and making and changing the sets a bot owns."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.types import File, InputSticker, MaskPosition, Sticker, StickerSet, Thumbnail
from test_message_effects import run

SET = {
    "v": 1,
    "name": "cats_by_bot",
    "title": "Cats",
    "sticker_type": "regular",
    "stickers": [
        {
            "v": 1,
            "file_id": "STICKER",
            "file_unique_id": "U",
            "mime_type": "image/webp",
            "width": 512,
            "height": 512,
            "emoji": "😺",
            "set_name": "cats_by_bot",
        }
    ],
    "thumbnail": {"v": 1, "file_id": "T", "file_unique_id": "TU", "width": 100, "height": 100},
}


def _client(replies=None):
    app = oxigram.Client("t_sticker_sets", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies or {}, default=True)
    object.__setattr__(app, "_client", native)
    return app, native


def test_get_sticker_set():
    app, native = _client({"get_sticker_set": SET})
    sticker_set = run(app.get_sticker_set("cats_by_bot"))
    assert isinstance(sticker_set, StickerSet)
    assert (sticker_set.name, sticker_set.title, sticker_set.sticker_type) == (
        "cats_by_bot",
        "Cats",
        "regular",
    )
    (sticker,) = sticker_set.stickers
    assert isinstance(sticker, Sticker)
    assert (sticker.emoji, sticker.set_name) == ("😺", "cats_by_bot")
    assert isinstance(sticker_set.thumbnail, Thumbnail) and sticker_set.thumbnail.width == 100
    assert native.last("get_sticker_set").args == {"name": "cats_by_bot"}


def test_upload_sticker_file(tmp_path):
    file = {"v": 1, "file_id": "F", "file_unique_id": "FU", "file_size": 10}
    app, native = _client({"upload_sticker_file": file})
    uploaded = run(app.upload_sticker_file(42, b"webp", "static"))
    assert isinstance(uploaded, File)
    assert (uploaded.file_id, uploaded.file_unique_id, uploaded.file_size) == ("F", "FU", 10)
    assert native.last("upload_sticker_file").args == {
        "user_id": 42,
        "sticker": b"webp",
        "sticker_format": "static",
    }
    path = tmp_path / "cat.tgs"
    path.write_bytes(b"tgs")
    run(app.upload_sticker_file(42, path, "animated"))
    assert native.last("upload_sticker_file").args["sticker"] == str(path)


def test_create_new_sticker_set_sends_files_and_items_apart():
    app, native = _client()
    stickers = [
        InputSticker("FILE_ID", "static", ["😺", "🐱"], keywords=["cat"]),
        InputSticker(b"webm", "video", ["🎬"], mask_position=MaskPosition("eyes", 0.5, 0, 2)),
    ]
    assert run(app.create_new_sticker_set(42, "cats_by_bot", "Cats", stickers)) is True
    assert native.last("create_new_sticker_set").args == {
        "user_id": 42,
        "name": "cats_by_bot",
        "title": "Cats",
        "stickers": ["FILE_ID", b"webm"],
        "items": [
            {
                "format": "static",
                "emoji_list": ["😺", "🐱"],
                "mask_position": None,
                "keywords": ["cat"],
            },
            {
                "format": "video",
                "emoji_list": ["🎬"],
                "mask_position": {"point": "eyes", "x_shift": 0.5, "y_shift": 0, "scale": 2},
                "keywords": [],
            },
        ],
        "sticker_type": "regular",
        "needs_repainting": False,
    }
    run(
        app.create_new_sticker_set(
            42, "e_by_bot", "E", stickers[:1], sticker_type="custom_emoji", needs_repainting=True
        )
    )
    call = native.last("create_new_sticker_set").args
    assert (call["sticker_type"], call["needs_repainting"]) == ("custom_emoji", True)
    with pytest.raises(TypeError):
        run(app.create_new_sticker_set(42, "x_by_bot", "X", ["FILE_ID"]))  # type: ignore[list-item]


def test_add_and_replace_stickers():
    app, native = _client()
    sticker = InputSticker("FILE_ID", "static", ["😺"])
    assert run(app.add_sticker_to_set(42, "cats_by_bot", sticker)) is True
    assert native.last("add_sticker_to_set").args == {
        "user_id": 42,
        "name": "cats_by_bot",
        "sticker": "FILE_ID",
        "item": {"format": "static", "emoji_list": ["😺"], "mask_position": None, "keywords": []},
    }
    assert run(app.replace_sticker_in_set(42, "cats_by_bot", "OLD", sticker)) is True
    call = native.last("replace_sticker_in_set").args
    assert (call["user_id"], call["old_sticker"], call["sticker"]) == (42, "OLD", "FILE_ID")


def test_change_stickers_in_a_set():
    app, native = _client()
    assert run(app.set_sticker_position_in_set("S", 3)) is True
    assert native.last("set_sticker_position_in_set").args == {"sticker": "S", "position": 3}
    assert run(app.delete_sticker_from_set("S")) is True
    assert native.last("delete_sticker_from_set").args == {"sticker": "S"}

    run(app.set_sticker_emoji_list("S", ["😺", "🐱"]))
    assert native.last("change_sticker").args == {
        "sticker": "S",
        "emoji": "😺🐱",
        "keywords": None,
        "mask_position": None,
    }
    run(app.set_sticker_keywords("S", ["cat", "meow"]))
    assert native.last("change_sticker").args["keywords"] == "cat,meow"
    run(app.set_sticker_keywords("S"))
    assert native.last("change_sticker").args["keywords"] == ""
    run(app.set_sticker_mask_position("S", MaskPosition("chin")))
    assert native.last("change_sticker").args == {
        "sticker": "S",
        "emoji": None,
        "keywords": None,
        "mask_position": {"point": "chin", "x_shift": 0.0, "y_shift": 0.0, "scale": 1.0},
    }


def test_change_sticker_sets():
    app, native = _client()
    assert run(app.set_sticker_set_title("cats_by_bot", "More cats")) is True
    assert native.last("set_sticker_set_title").args == {
        "name": "cats_by_bot",
        "title": "More cats",
    }
    run(app.set_sticker_set_thumbnail("cats_by_bot", 42, "static", b"png"))
    assert native.last("set_sticker_set_thumbnail").args == {
        "name": "cats_by_bot",
        "user_id": 42,
        "format": "static",
        "thumbnail": b"png",
    }
    run(app.set_sticker_set_thumbnail("cats_by_bot", 42, "static"))
    assert native.last("set_sticker_set_thumbnail").args["thumbnail"] is None
    run(app.set_custom_emoji_sticker_set_thumbnail("e_by_bot", "5368324170671202286"))
    assert native.last("set_custom_emoji_sticker_set_thumbnail").args == {
        "name": "e_by_bot",
        "custom_emoji_id": 5368324170671202286,
    }
    run(app.set_custom_emoji_sticker_set_thumbnail("e_by_bot"))
    assert native.last("set_custom_emoji_sticker_set_thumbnail").args["custom_emoji_id"] is None
    assert run(app.delete_sticker_set("cats_by_bot")) is True
    assert native.last("delete_sticker_set").args == {"name": "cats_by_bot"}
