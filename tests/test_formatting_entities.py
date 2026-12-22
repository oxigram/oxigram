"""Entities past Pyrogram 2.0.106: expandable blockquotes and dates. Clients
created from ``oxigram`` receive, parse and write them; the shims' clients
see what Pyrogram did (a plain blockquote, the date as plain text) and keep
its parse-mode dialect."""

from __future__ import annotations

import asyncio
import inspect

import hydrogram
import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder, envelope
from oxigram.enums import MessageEntityType, ParseMode
from oxigram.parser import Parser
from oxigram.types import Message, MessageEntity

SENT = envelope("ok", message_id=50)["message"]
DATE = {"unix_time": 1647531900, "date_time_format": "wDT"}


def run(value):
    """Await a coroutine; outside a loop the call already ran synchronously."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client(cls=oxigram.Client):
    app = cls("t_formatting", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=SENT)
    object.__setattr__(app, "_client", native)
    return app, native


def received(cls=oxigram.Client):
    data = envelope("quote then tomorrow")["message"]
    data["entities"] = [
        {"type": "expandable_blockquote", "offset": 0, "length": 5},
        {"type": "date_time", "offset": 11, "length": 8, **DATE},
    ]
    return Message._from_dict(_client(cls)[0], data)


def test_received_entities():
    message = received()
    quote, date = message.entities
    assert quote.type is MessageEntityType.EXPANDABLE_BLOCKQUOTE
    assert date.type is MessageEntityType.DATE_TIME
    assert (date.unix_time, date.date_time_format) == (1647531900, "wDT")
    assert message.text.html == (
        '<blockquote expandable>quote</blockquote> then <tg-time unix="1647531900" '
        'format="wDT">tomorrow</tg-time>'
    )
    assert message.text.markdown == (
        "**> quote\n then ![tomorrow](tg://time?unix=1647531900&format=wDT)"
    )


@pytest.mark.parametrize("shim", [pyrogram.Client, hydrogram.Client])
def test_the_shims_see_what_pyrogram_did(shim):
    message = received(shim)
    assert [entity.type for entity in message.entities] == [MessageEntityType.BLOCKQUOTE]
    assert message.text.html == "<blockquote>quote</blockquote> then tomorrow"


def test_the_shims_quotes_and_poll_explanations_are_gated_too():
    data = envelope("x")["message"]
    data["quote"] = {
        "text": "quoted",
        "entities": [{"type": "date_time", "offset": 0, "length": 6, **DATE}],
    }
    assert Message._from_dict(_client(pyrogram.Client)[0], data).quote.entities is None
    assert Message._from_dict(_client()[0], data).quote.entities[0].type is (
        MessageEntityType.DATE_TIME
    )


def parse(text, mode=ParseMode.HTML, cls=oxigram.Client):
    return run(Parser(_client(cls)[0]).parse(text, mode))


def test_html_reads_the_new_tags():
    parsed = parse(
        '<blockquote expandable>q</blockquote> <tg-time unix="5" format="r">now</tg-time>'
    )
    assert parsed["message"] == "q now"
    assert parsed["entities"] == [
        {"type": "expandable_blockquote", "offset": 0, "length": 1},
        {
            "type": "date_time",
            "offset": 2,
            "length": 3,
            "unix_time": 5,
            "date_time_format": "r",
        },
    ]
    with pytest.raises(ValueError, match="unix"):
        parse("<tg-time>soon</tg-time>")


def test_markdown_reads_dates():
    parsed = parse("at ![noon](tg://time?unix=7&format=t)!", ParseMode.DEFAULT)
    assert parsed["message"] == "at noon!"
    assert parsed["entities"][0]["type"] == "date_time"
    assert parsed["entities"][0]["date_time_format"] == "t"
    # any other image-style link stays Pyrogram's
    other = parse("![x](https://a.example)", ParseMode.DEFAULT)
    assert other["message"] == "!x"
    assert other["entities"][0]["type"] == "text_link"


@pytest.mark.parametrize("shim", [pyrogram.Client, hydrogram.Client])
def test_the_shims_keep_pyrogram_dialect(shim):
    parsed = parse(
        "<blockquote expandable>q</blockquote> <tg-time unix='5'>now</tg-time>", cls=shim
    )
    assert parsed["message"] == "q now"
    assert parsed["entities"] == [{"type": "blockquote", "offset": 0, "length": 1}]
    markdown = parse("![noon](tg://time?unix=7)", ParseMode.DEFAULT, cls=shim)
    assert markdown["message"] == "!noon"
    assert markdown["entities"][0]["type"] == "text_link"


def test_sending_dates():
    app, native = _client()
    run(app.send_message(111, '<tg-time unix="9" format="d">today</tg-time>'))
    entities = native.last("send_message")["entities"]
    assert entities == [
        {"type": "date_time", "offset": 0, "length": 5, "unix_time": 9, "date_time_format": "d"}
    ]
    entity = MessageEntity(type=MessageEntityType.DATE_TIME, length=3, unix_time=9)
    assert entity._to_native_dict()["date_time_format"] == ""


@pytest.mark.parametrize("mode", [ParseMode.DEFAULT, ParseMode.MARKDOWN])
def test_markdown_dates_after_other_markup_and_in_strict_markdown(mode):
    """The ``!`` before a date link is found after earlier markup lengthened
    the text, and strict MARKDOWN (which escapes ``&``) keeps the format."""
    parsed = parse("**a** `b` ![noon](tg://time?unix=7&format=t)", mode)
    assert parsed["message"] == "a b noon"
    date = parsed["entities"][-1]
    assert (date["type"], date["unix_time"], date["date_time_format"]) == ("date_time", 7, "t")


def test_a_received_date_round_trips_through_markdown():
    data = envelope("see you tomorrow & after")["message"]
    data["entities"] = [
        {"type": "bold", "offset": 0, "length": 3},
        {"type": "date_time", "offset": 8, "length": 8, **DATE},
    ]
    message = Message._from_dict(_client()[0], data)
    for mode in (ParseMode.DEFAULT, ParseMode.MARKDOWN):
        parsed = parse(message.text.markdown, mode)
        assert parsed["message"] == data["text"]
        assert parsed["entities"] == data["entities"]


@pytest.mark.parametrize(
    ("text", "message", "entities"),
    [
        ("<tg-spoiler>x</tg-spoiler>", "x", [("spoiler", 0, 1)]),
        (
            '<span class="tg-spoiler">a<span>b</span>c</span> <span>d</span>',
            "abc d",
            [("spoiler", 0, 3)],
        ),
        ("<ins>x</ins>", "x", [("underline", 0, 1)]),
        ("<pre><code>x</code></pre> <code>y</code>", "x y", [("pre", 0, 1), ("code", 2, 1)]),
    ],
)
def test_html_reads_the_bot_api_tags(text, message, entities):
    parsed = parse(text)
    assert parsed["message"] == message
    assert [(e["type"], e["offset"], e["length"]) for e in parsed["entities"]] == entities
    # Pyrogram strips those it does not know
    legacy = parse(text, cls=pyrogram.Client)
    assert legacy["message"] == message
    assert legacy["entities"] != parsed["entities"]


def test_html_reads_code_languages_and_custom_emoji():
    parsed = parse('<pre><code class="language-python">x</code></pre>')
    assert parsed["entities"] == [{"type": "pre", "offset": 0, "length": 1, "language": "python"}]
    parsed = parse('<tg-emoji emoji-id="5">x</tg-emoji>')
    assert parsed["entities"] == [
        {"type": "custom_emoji", "offset": 0, "length": 1, "custom_emoji_id": 5}
    ]
    with pytest.raises(ValueError, match="emoji-id"):
        parse("<tg-emoji>x</tg-emoji>")
    assert parse("<tg-emoji>x</tg-emoji>", cls=pyrogram.Client)["entities"] is None


def with_entities(text, entities, cls=oxigram.Client):
    data = envelope(text)["message"]
    data["entities"] = entities
    return Message._from_dict(_client(cls)[0], data)


@pytest.mark.parametrize(
    ("text", "entities"),
    [
        ("a <b> b", [{"type": "bold", "offset": 0, "length": 1}]),
        ("<i>no</i> & &lt; &amp;lt;", []),
        ("&lt;", [{"type": "bold", "offset": 0, "length": 4}]),
        (
            "x <y>",
            [{"type": "text_link", "offset": 0, "length": 1, "url": 'http://a/?a=1&copy=2"q<'}],
        ),
        ("x", [{"type": "pre", "offset": 0, "length": 1, "language": 'a"b'}]),
    ],
)
def test_received_text_round_trips_through_html(text, entities):
    parsed = parse(with_entities(text, entities).text.html)
    assert parsed["message"] == text
    assert (parsed["entities"] or []) == entities


@pytest.mark.parametrize("shim", [pyrogram.Client, hydrogram.Client])
def test_the_shims_keep_pyrogram_html(shim):
    bold = [{"type": "bold", "offset": 0, "length": 1}]
    assert with_entities("a <b> b", bold, shim).text.html == "<b>a</b> <b> b"
    assert parse("&amp;lt;", cls=shim)["message"] == "<"


MARKDOWN_MODES = [ParseMode.DEFAULT, ParseMode.MARKDOWN]


def spans(parsed):
    return [
        (e["type"], e["offset"], e["length"], e.get("url", e.get("language")))
        for e in parsed["entities"] or []
    ]


@pytest.mark.parametrize("mode", MARKDOWN_MODES)
@pytest.mark.parametrize(
    ("text", "message", "entities"),
    [
        # a code block on one line has no language, and keeps its text
        ("```x y```", "x y", [("pre", 0, 3, "")]),
        ("```x", "x", []),
        ("```py\nx\n```", "x", [("pre", 0, 1, "py")]),
        # parentheses in a URL
        ("[a](http://x/(y)) b)", "a b)", [("text_link", 0, 1, "http://x/(y)")]),
        ("[a](http://x/(y) (b))", "a (b))", [("text_link", 0, 1, "http://x/(y")]),
        ("([a](http://x))", "(a)", [("text_link", 1, 1, "http://x")]),
        ('[a](http://x/"b)', "a", [("text_link", 0, 1, 'http://x/"b')]),
        # formatting in a link's text
        ("[a **b**](u)", "a b", [("text_link", 0, 3, "u"), ("bold", 2, 1, None)]),
        ("**[a ** b](u)**", "a ** b", [("text_link", 0, 6, "u"), ("bold", 0, 6, None)]),
        # what is in code stays as it is, also before the same markup
        ("`**` **b**", "** b", [("code", 0, 2, None), ("bold", 3, 1, None)]),
    ],
)
def test_markdown_keeps_what_pyrogram_loses(mode, text, message, entities):
    parsed = parse(text, mode)
    assert parsed["message"] == message
    assert sorted(spans(parsed), key=str) == sorted(entities, key=str)


@pytest.mark.parametrize("shim", [pyrogram.Client, hydrogram.Client])
def test_the_shims_keep_pyrogram_markdown(shim):
    assert parse("```x```", ParseMode.DEFAULT, shim)["message"] == ""
    assert parse("[a](http://x/(y))", ParseMode.DEFAULT, shim)["message"] == "a)"
    assert parse("[a **b**](u)", ParseMode.DEFAULT, shim)["message"] == "a **b**"


@pytest.mark.parametrize("mode", MARKDOWN_MODES)
@pytest.mark.parametrize(
    ("url", "read"),
    [
        ("http://a/(b)", "http://a/(b)"),
        ("http://a/b)", "http://a/b%29"),
        ("http://a/(", "http://a/%28"),
    ],
)
def test_links_round_trip_through_markdown(mode, url, read):
    link = [{"type": "text_link", "offset": 0, "length": 1, "url": url}]
    parsed = parse(with_entities("x)y", link).text.markdown, mode)
    assert parsed["message"] == "x)y"
    assert parsed["entities"][0]["url"] == read


@pytest.mark.parametrize("mode", MARKDOWN_MODES)
@pytest.mark.parametrize(
    ("text", "message", "entities"),
    [
        ("> a\n>\n> b\nc", "a\n\nb\nc", [("blockquote", 0, 4, None)]),
        ("x\n**> a\n> b", "x\na\nb", [("expandable_blockquote", 2, 3, None)]),
        ("> a **b**", "a b", [("blockquote", 0, 3, None), ("bold", 2, 1, None)]),
        (
            "> ```py\n> x\n> ```",
            "x",
            [("blockquote", 0, 1, None), ("pre", 0, 1, "py")],
        ),
        # not quotes
        ("x\n**> a**", "x\n> a", [("bold", 2, 3, None)]),
        (">a >_< 1 > 2", ">a >_< 1 > 2", []),
        ("x\n```\n> a\n```", "x\n\n> a", [("pre", 2, 4, "")]),
    ],
)
def test_markdown_reads_quotes(mode, text, message, entities):
    parsed = parse(text, mode)
    assert parsed["message"] == message
    assert sorted(spans(parsed), key=str) == sorted(entities, key=str)


@pytest.mark.parametrize("shim", [pyrogram.Client, hydrogram.Client])
def test_the_shims_do_not_read_or_write_markdown_quotes(shim):
    assert parse("> a", ParseMode.DEFAULT, shim) == {"message": "> a", "entities": None}
    quote = [{"type": "blockquote", "offset": 0, "length": 1}]
    assert with_entities("a", quote, shim).text.markdown == "```a```"


@pytest.mark.parametrize("mode", MARKDOWN_MODES)
@pytest.mark.parametrize(
    ("text", "entities", "message"),
    [
        ("x\na😀\nb\ny", [("blockquote", 2, 5), ("bold", 3, 2), ("italic", 8, 1)], None),
        ("a\nb", [("expandable_blockquote", 0, 3), ("bold", 0, 3)], None),
        ("a\n\nb", [("blockquote", 0, 1), ("blockquote", 3, 1)], None),
        # quotes take whole lines
        ("a\nb", [("blockquote", 0, 1), ("blockquote", 2, 1)], "a\n\nb"),
        ("a b c", [("blockquote", 2, 1)], "a \nb\n c"),
    ],
)
def test_quotes_round_trip_through_markdown(mode, text, entities, message):
    data = [{"type": t, "offset": o, "length": n} for t, o, n in entities]
    parsed = parse(with_entities(text, data).text.markdown, mode)
    assert parsed["message"] == (message or text)
    assert sorted(e["type"] for e in parsed["entities"]) == sorted(t for t, _, _ in entities)
    if message is None:
        got = [(e["type"], e["offset"], e["length"]) for e in parsed["entities"]]
        assert sorted(got) == sorted(entities)


def test_formatting_across_a_quote_is_split_at_its_edges():
    message = with_entities(
        "a\nb\nc",
        [
            {"type": "bold", "offset": 0, "length": 5},
            {"type": "blockquote", "offset": 2, "length": 1},
        ],
    )
    assert message.text.markdown == "**a**\n> **b**\n**c**"
