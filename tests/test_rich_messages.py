"""Rich messages past Pyrogram 2.0.106: ``Message.rich_message`` with its
blocks and rich texts, quotes of rich messages, and what the shims see."""

from __future__ import annotations

import oxigram
import pyrogram
from conftest import envelope
from oxigram.types import (
    Animation,
    CopyTextButton,
    Location,
    Message,
    Photo,
    RichBlockAnimation,
    RichBlockBlockQuotation,
    RichBlockButtons,
    RichBlockList,
    RichBlockMap,
    RichBlockParagraph,
    RichBlockPhoto,
    RichBlockSectionHeading,
    RichBlockTable,
    RichMessage,
    RichMessageButton,
    RichTextAnchorLink,
    RichTextBold,
    RichTextButton,
    RichTextCustomEmoji,
    RichTextDateTime,
    RichTextTextMention,
    RichTextUrl,
    User,
)

PHOTO = {"v": 1, "file_id": "AgAC", "file_unique_id": "AQAD", "width": 800, "height": 600}
ANIMATION = {"v": 1, "file_id": "CgAC", "file_unique_id": "AgAD", "duration": 3}
RICH = {
    "blocks": [
        {"type": "heading", "text": "Report", "size": 1},
        {
            "type": "paragraph",
            "text": [
                "Hi ",
                {"type": "bold", "text": {"type": "url", "text": "there", "url": "https://t.me"}},
                {"type": "custom_emoji", "custom_emoji_id": "5", "alternative_text": "🙂"},
                {"type": "date_time", "text": "now", "unix_time": 1, "date_time_format": "r"},
                {"type": "text_mention", "text": "you", "user": {"v": 1, "id": 9}},
                {"type": "anchor_link", "text": "top", "anchor_name": ""},
                {
                    "type": "button",
                    "button": {"text": "Copy", "copy_text": "x", "style": "primary"},
                },
                {"type": "no_such_kind", "text": "?"},
            ],
        },
        {
            "type": "list",
            "items": [
                {
                    "label": "1.",
                    "blocks": [{"type": "paragraph", "text": "one"}],
                    "has_checkbox": True,
                    "value": 1,
                    "type": "1",
                }
            ],
        },
        {
            "type": "blockquote",
            "blocks": [{"type": "paragraph", "text": "quoted"}],
            "credit": "me",
        },
        {
            "type": "table",
            "cells": [[{"text": "h", "is_header": True, "align": "left", "valign": "top"}]],
            "is_bordered": True,
        },
        {
            "type": "map",
            "location": {"latitude": 41.9, "longitude": 12.5},
            "zoom": 14,
            "width": 300,
            "height": 200,
            "caption": {"text": "Rome", "credit": None},
        },
        {
            "type": "buttons",
            "buttons": [
                {"text": "Go", "callback_data": "go", "style": "link"},
                {"text": "Me", "user_id": 7},
                {"text": "Bin", "callback_data_b64": "AP8"},
            ],
            "align": "center",
        },
        {"type": "photo", "photo": PHOTO, "has_spoiler": True, "caption": None},
        {"type": "animation", "animation": ANIMATION, "caption": {"text": "loop"}},
        {"type": "no_such_block"},
    ],
    "is_rtl": True,
}


def message(cls=oxigram.Client, **fields):
    app = cls("t_rich_messages", api_id=1, api_hash="h", workers=1)
    data = envelope("Report\nHi there")["message"]
    data.update(**fields)
    return Message._from_dict(app, data)


def test_rich_message_blocks():
    msg = message(rich_message=RICH)
    assert msg.text == "Report\nHi there"
    rich = msg.rich_message
    assert isinstance(rich, RichMessage) and rich.is_rtl
    kinds = [type(block) for block in rich.blocks]
    assert kinds == [
        RichBlockSectionHeading,
        RichBlockParagraph,
        RichBlockList,
        RichBlockBlockQuotation,
        RichBlockTable,
        RichBlockMap,
        RichBlockButtons,
        RichBlockPhoto,
        RichBlockAnimation,
    ]
    heading = rich.blocks[0]
    assert (heading.type, heading.text, heading.size) == ("heading", "Report", 1)
    item = rich.blocks[2].items[0]
    assert (item.label, item.has_checkbox, item.is_checked, item.value, item.type) == (
        "1.",
        True,
        None,
        1,
        "1",
    )
    assert rich.blocks[2].items[0].blocks[0].text == "one"
    quote = rich.blocks[3]
    assert quote.credit == "me" and quote.blocks[0].text == "quoted"
    cell = rich.blocks[4].cells[0][0]
    assert (cell.text, cell.is_header, cell.align) == ("h", True, "left")
    assert rich.blocks[4].is_bordered and rich.blocks[4].is_striped is None
    map_block = rich.blocks[5]
    assert isinstance(map_block.location, Location) and map_block.location.latitude == 41.9
    assert map_block.caption.text == "Rome" and map_block.caption.credit is None
    photo = rich.blocks[7]
    assert isinstance(photo.photo, Photo) and photo.photo.width == 800 and photo.has_spoiler
    assert isinstance(rich.blocks[8].animation, Animation)
    assert rich.blocks[8].caption.text == "loop"


def test_rich_texts_and_buttons():
    rich = message(rich_message=RICH).rich_message
    text = rich.blocks[1].text
    assert text[0] == "Hi "
    bold = text[1]
    assert isinstance(bold, RichTextBold) and bold.type == "bold"
    assert isinstance(bold.text, RichTextUrl) and bold.text.url == "https://t.me"
    assert isinstance(text[2], RichTextCustomEmoji) and text[2].custom_emoji_id == "5"
    assert isinstance(text[3], RichTextDateTime) and text[3].date_time_format == "r"
    mention = text[4]
    assert isinstance(mention, RichTextTextMention) and isinstance(mention.user, User)
    assert mention.user.id == 9
    assert isinstance(text[5], RichTextAnchorLink) and text[5].anchor_name == ""
    button = text[6]
    assert isinstance(button, RichTextButton)
    assert isinstance(button.button, RichMessageButton)
    assert isinstance(button.button.copy_text, CopyTextButton)
    assert button.button.style == "primary"
    # an unknown kind shows as nothing
    assert text[7] == ""
    go, me, binary = rich.blocks[6].buttons
    assert (go.text, go.callback_data, go.style) == ("Go", "go", "link")
    assert me.url == "tg://user?id=7"
    assert binary.callback_data == b"\x00\xff"
    assert rich.blocks[6].align == "center"


def test_quotes_of_rich_messages():
    msg = message(
        reply_to_message_id=4,
        quote={
            "text": "",
            "entities": None,
            "rich_texts": ["he", {"type": "italic", "text": "llo"}],
            "position": 0,
            "is_manual": True,
        },
    )
    assert msg.quote.rich_texts[0] == "he"
    assert msg.quote.rich_texts[1].text == "llo"
    plain = message(quote={"text": "x", "position": 0, "is_manual": False})
    assert plain.quote.rich_texts is None


def test_the_shims_keep_the_text():
    msg = message(pyrogram.Client, rich_message=RICH)
    assert msg.text == "Report\nHi there"
    assert msg.media is None and msg.service is None
