"""Inline buttons past Pyrogram 2.0.106: ``copy_text`` and
``switch_inline_query_chosen_chat``, sent and received."""

from __future__ import annotations

from oxigram.types import (
    CopyTextButton,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    SwitchInlineQueryChosenChat,
)


def test_new_buttons_serialize():
    markup = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("copy", copy_text=CopyTextButton("ABC-123")),
                InlineKeyboardButton(
                    "share",
                    switch_inline_query_chosen_chat=SwitchInlineQueryChosenChat(
                        "q", allow_user_chats=True, allow_group_chats=True
                    ),
                ),
            ]
        ]
    )
    copy, share = markup._to_native()["rows"][0]
    assert copy == {"text": "copy", "copy_text": "ABC-123"}
    assert share["switch_inline_query_chosen_chat"] == {
        "query": "q",
        "allow_user_chats": True,
        "allow_bot_chats": False,
        "allow_group_chats": True,
        "allow_channel_chats": False,
    }


def test_received_buttons_round_trip():
    chosen = {
        "query": "q",
        "allow_user_chats": False,
        "allow_bot_chats": True,
        "allow_group_chats": False,
        "allow_channel_chats": True,
    }
    markup = InlineKeyboardMarkup._from_dict(
        {
            "inline_keyboard": [
                [
                    {"text": "copy", "copy_text": "ABC"},
                    {
                        "text": "share",
                        "switch_inline_query": "q",
                        "switch_inline_query_chosen_chat": chosen,
                    },
                ]
            ]
        }
    )
    copy, share = markup.inline_keyboard[0]
    assert copy.copy_text is not None and copy.copy_text.text == "ABC"
    # the query stays where Pyrogram put it
    assert share.switch_inline_query == "q"
    assert share.switch_inline_query_chosen_chat is not None
    assert share.switch_inline_query_chosen_chat.allow_channel_chats is True
    # sent back, the chosen-chat kind wins
    assert markup._to_native()["rows"][0][1]["switch_inline_query_chosen_chat"] == chosen
