"""Rich messages past Pyrogram 2.0.106: ``Message.rich_message`` with its
blocks and rich texts, quotes of rich messages, and what the shims see."""

from __future__ import annotations

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.types import (
    Animation,
    CopyTextButton,
    InlineQueryResultArticle,
    InputMediaDocument,
    InputMediaPhoto,
    InputMediaVideo,
    InputMediaVoiceNote,
    InputRichBlockButtons,
    InputRichBlockCollage,
    InputRichBlockList,
    InputRichBlockListItem,
    InputRichBlockParagraph,
    InputRichBlockPhoto,
    InputRichBlockTable,
    InputRichBlockThinking,
    InputRichBlockVoiceNote,
    InputRichMessage,
    InputRichMessageContent,
    InputRichMessageMedia,
    Location,
    Message,
    Photo,
    ReplyParameters,
    RichBlockAnimation,
    RichBlockBlockQuotation,
    RichBlockButtons,
    RichBlockCaption,
    RichBlockList,
    RichBlockMap,
    RichBlockParagraph,
    RichBlockPhoto,
    RichBlockSectionHeading,
    RichBlockTable,
    RichBlockTableCell,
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
from test_message_effects import run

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


# -- sending ---------------------------------------------------------------


def _client(reply=None):
    app = oxigram.Client("t_rich_send", api_id=1, api_hash="h", workers=1)
    sent = envelope("")["message"]
    native = NativeRecorder(
        {"resolve_peer": {"type": "user", "id": 7, "access_hash": 77}},
        default=reply if reply is not None else sent,
    )
    object.__setattr__(app, "_client", native)
    return app, native


def test_send_rich_message_markdown_and_options():

    app, native = _client()
    msg = run(
        app.send_rich_message(
            42,
            InputRichMessage(markdown="# Hi", is_rtl=True),
            disable_notification=True,
            reply_parameters=ReplyParameters(
                5, quote_rich_texts=["he", RichTextBold("llo")], quote_position=0
            ),
        )
    )
    assert isinstance(msg, Message)
    call = native.last("send_rich_message")
    assert call["chat_id"] == 42
    assert call["rich_message"] == {
        "is_rtl": True,
        "skip_entity_detection": False,
        "markdown": "# Hi",
        "media": [],
    }
    assert call["media"] is None
    assert call["send_options"]["disable_notification"] is True
    assert call["send_options"]["reply_to"]["quote_rich_texts"] == [
        "he",
        {"type": "bold", "text": "llo"},
    ]


def test_send_rich_message_blocks_with_media_and_buttons():

    app, native = _client()
    blocks = [
        InputRichBlockParagraph(["a ", RichTextTextMention("you", User(id=9))]),
        InputRichBlockList(
            [InputRichBlockListItem([InputRichBlockParagraph("x")], has_checkbox=True, type="1")]
        ),
        InputRichBlockCollage(
            [InputRichBlockPhoto(InputMediaPhoto(b"\x89PNG", has_spoiler=True))],
            caption=RichBlockCaption("pics", credit="me"),
        ),
        InputRichBlockVoiceNote(InputMediaVoiceNote("AwACAgIAAxkBAAI", duration=3)),
        InputRichBlockTable([[RichBlockTableCell("c", align="center")]], is_bordered=True),
        InputRichBlockButtons(
            [
                RichMessageButton("Go", callback_data="go", style="link"),
                RichMessageButton("Me", url="tg://user?id=7"),
            ],
            align="right",
        ),
    ]
    run(app.send_rich_message(42, InputRichMessage(blocks=blocks)))
    call = native.last("send_rich_message")
    sent = call["rich_message"]["blocks"]
    assert sent[0] == {
        "type": "paragraph",
        "text": ["a ", {"type": "text_mention", "text": "you", "user": 9}],
    }
    assert sent[1]["items"] == [
        {"blocks": [{"type": "paragraph", "text": "x"}], "has_checkbox": True, "type": "1"}
    ]
    assert sent[2] == {
        "type": "collage",
        "blocks": [{"type": "photo", "photo": 0}],
        "caption": {"text": "pics", "credit": "me"},
    }
    assert sent[3] == {"type": "voice_note", "voice_note": 1}
    assert sent[4]["cells"] == [[{"text": "c", "align": "center", "valign": "top"}]]
    go, me = sent[5]["buttons"]
    assert go == {"text": "Go", "style": "link", "button": {"text": "", "callback_data": "go"}}
    # a user link becomes a user button, with the user's access hash
    assert me["button"] == {"text": "", "user_id": 7, "access_hash": 77}
    media = call["media"]
    assert media[0][0] == b"\x89PNG" and media[0][2]["kind"] == "photo"
    assert media[0][2]["has_spoiler"] is True
    assert media[1][0] == "AwACAgIAAxkBAAI"
    assert media[1][2] == {"kind": "voice", "duration": 3, "file_name": None}


def test_rich_message_html_media_and_errors():

    app, native = _client()
    run(
        app.send_rich_message(
            42,
            InputRichMessage(
                html='<img src="tg://photo?id=a"/>',
                media=[InputRichMessageMedia("a", InputMediaDocument("doc.zip"))],
                skip_entity_detection=True,
            ),
        )
    )
    call = native.last("send_rich_message")
    assert call["rich_message"]["media"] == [{"id": "a", "media": 0}]
    assert call["rich_message"]["skip_entity_detection"] is True
    assert call["media"][0][0] == "doc.zip"
    with pytest.raises(ValueError, match="exactly one"):
        run(app.send_rich_message(42, InputRichMessage(markdown="a", html="b")))
    with pytest.raises(ValueError, match="photo block"):
        run(
            app.send_rich_message(
                42, InputRichMessage(blocks=[InputRichBlockPhoto(InputMediaVideo("v"))])
            )
        )
    with pytest.raises(TypeError):
        run(app.send_rich_message(42, "# plain text"))


def test_edits_take_a_rich_message():

    app, native = _client()
    rich = InputRichMessage(markdown="**new**")
    run(app.edit_message_text(42, 7, rich_message=rich))
    call = native.last("edit_message_text")
    assert call["rich_message"]["markdown"] == "**new**"
    assert call["rich_media"] is None
    run(app.edit_message_text(42, 7, "plain"))
    assert native.last("edit_message_text")["rich_message"] is None
    with pytest.raises(ValueError, match="text or rich_message"):
        run(app.edit_message_text(42, 7))
    with pytest.raises(ValueError, match="text or rich_message"):
        run(app.edit_message_text(42, 7, "x", rich_message=rich))

    app, native = _client(reply=True)
    assert run(app.edit_ephemeral_message_text(42, 9, 3, rich_message=rich))
    assert native.last("edit_ephemeral_message_text")["rich_message"]["markdown"] == "**new**"
    assert run(app.edit_inline_text("AQAAAAAAAAAAAAAAAAAAAAA", rich_message=rich))
    assert native.last("edit_inline_message")["rich_message"]["markdown"] == "**new**"


def test_send_rich_message_draft():
    app, native = _client(reply=True)
    rich = InputRichMessage(blocks=[InputRichBlockThinking("Thinking…")])
    assert run(app.send_rich_message_draft(42, 7, rich, message_thread_id=3, can_stop=True))
    assert native.last("send_rich_message_draft").args == {
        "chat_id": 42,
        "draft_id": 7,
        "rich_message": {
            "is_rtl": False,
            "skip_entity_detection": False,
            "blocks": [{"type": "thinking", "text": "Thinking…"}],
        },
        "media": None,
        "message_thread_id": 3,
        "can_stop": True,
        "keep_on_stop": False,
    }
    with pytest.raises(ValueError, match="non-zero"):
        run(app.send_rich_message_draft(42, 0, rich))


def test_inline_results_send_rich_messages():
    app, native = _client(reply=True)
    content = InputRichMessageContent(InputRichMessage(html="<b>hi</b>"))
    run(app.answer_inline_query("5", [InlineQueryResultArticle("Rich", content, id="r1")]))
    (written,) = native.last("answer_inline_query").args["results"]
    assert written["send_message"] == {
        "kind": "rich",
        "rich_message": {
            "is_rtl": False,
            "skip_entity_detection": False,
            "html": "<b>hi</b>",
            "media": [],
        },
        "reply_markup": None,
    }
    with_file = InputRichMessage(
        markdown="![](tg://photo?id=p)",
        media=[InputRichMessageMedia("p", InputMediaPhoto("AgAC"))],
    )
    with pytest.raises(ValueError, match="can't carry files"):
        run(
            app.answer_inline_query(
                "5",
                [InlineQueryResultArticle("Rich", InputRichMessageContent(with_file), id="r2")],
            )
        )
