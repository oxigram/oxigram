"""HTML widgets, past Pyrogram 2.0.106: widget messages, sending and
editing them, and the queries widgets send to the bot."""

from __future__ import annotations

import asyncio

import oxigram
import pyrogram
from conftest import envelope
from oxigram import filters
from oxigram.enums import MessageMediaType
from oxigram.types import ExternalReplyInfo, Message, Widget

WIDGET = {
    "id": "99",
    "width": 320,
    "height": None,
    "html": "<b>hi</b>",
    "public_data": '{"n":1}',
    "chat_data": None,
}


def message(cls=oxigram.Client, **fields):
    app = cls("t_widgets", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update({"text": None, **fields})
    return app, Message._from_dict(app, data)


def test_widget_messages():
    app, msg = message(media="widget", widget=WIDGET, caption="look")
    assert msg.media is MessageMediaType.WIDGET
    assert isinstance(msg.widget, Widget)
    assert (msg.widget.id, msg.widget.width, msg.widget.height) == ("99", 320, None)
    assert (msg.widget.html, msg.widget.public_data, msg.widget.chat_data) == (
        "<b>hi</b>",
        '{"n":1}',
        None,
    )
    assert msg.caption == "look"
    assert asyncio.run(filters.widget(app, msg))
    assert asyncio.run(filters.media(app, msg))

    app, plain = message(text="hi")
    assert plain.widget is None
    assert not asyncio.run(filters.widget(app, plain))


def test_external_replies_carry_the_widget():
    reply = ExternalReplyInfo._from_dict(
        None, {"origin": None, "media": "widget", "widget": WIDGET, "has_media_spoiler": False}
    )
    assert reply is not None
    assert reply.media is MessageMediaType.WIDGET
    assert reply.widget is not None
    assert reply.widget.html == "<b>hi</b>"


def test_shims_see_a_widget_message_as_text():
    _, msg = message(pyrogram.Client, media="widget", widget=WIDGET, caption="look")
    assert msg.media is None
    assert (msg.text, msg.caption) == ("look", None)
