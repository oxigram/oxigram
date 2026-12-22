"""Pyrogram 2.0.106's parse-mode dialect.

A clean-room reimplementation of the observable behavior: the same combined
Markdown+HTML default mode, the same strict-Markdown/HTML/disabled modes, the
same entity types and offsets (UTF-16 code units), and the same quirks —
``--`` underline, ``__`` italic, a ```` ```lang ```` first line consumed whole
as the pre language, no backslash escaping in Markdown, the HTML double
unescape, unknown tags stripped, unclosed tags dropped.

The behavior is pinned against real Pyrogram by the golden corpus
``tests/parse_mode_corpus.json`` (generated from its parser, no code copied).

Clients created from ``oxigram`` (not the shims) parse past it, with the Bot
API's syntax: ``<blockquote expandable>``, ``<tg-time unix=… format=…>``,
``<tg-spoiler>`` and ``<span class="tg-spoiler">``, ``<ins>``,
``<tg-emoji emoji-id=…>``, ``<pre><code class="language-…">`` and Markdown's
``![text](tg://time?unix=…&format=…)``. Their Markdown also has
quotes (lines that start with ``> ``; ``**> `` starts an expandable one) and
differs where Pyrogram's loses text: see :func:`_extended_html`.
"""

from __future__ import annotations

import html as html_module
import logging
import re
from copy import copy
from html.parser import HTMLParser as StdlibHTMLParser
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qs, urlsplit

from ._compat import is_legacy
from .enums import MessageEntityType, ParseMode

if TYPE_CHECKING:
    from .client import Client
    from .types import MessageEntity

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# UTF-16 surrogates — Telegram counts entity offsets/lengths in UTF-16 code
# units, so the parsers run on surrogate-augmented strings and de-surrogate
# the final text (Pyrogram's `parser.utils`, behaviorally).

_SMP_RE = re.compile(r"[\U00010000-\U0010FFFF]")


def add_surrogates(text: str) -> str:
    """Replace each astral code point with its UTF-16 surrogate pair."""
    import struct

    return _SMP_RE.sub(
        lambda match: "".join(
            chr(part) for part in struct.unpack("<HH", match.group().encode("utf-16le"))
        ),
        text,
    )


def remove_surrogates(text: str) -> str:
    """Fold surrogate pairs back into single code points."""
    return text.encode("utf-16", "surrogatepass").decode("utf-16")


def replace_once(source: str, old: str, new: str, start: int) -> str:
    """Replace the first occurrence of ``old`` at-or-after ``start``."""
    return source[:start] + source[start:].replace(old, new, 1)


# ---------------------------------------------------------------------------
# Markdown → HTML (Pyrogram's dialect: -- is underline, __ italic; no escapes)

BOLD_DELIM = "**"
ITALIC_DELIM = "__"
UNDERLINE_DELIM = "--"
STRIKE_DELIM = "~~"
SPOILER_DELIM = "||"
CODE_DELIM = "`"
PRE_DELIM = "```"

# A link's text ends at the first "](": the atomic group doesn't try the later
# ones, which can't match if that one has no ")" after it. Without it a text
# full of "[a](" takes cubic time.
MARKDOWN_RE = re.compile(
    r"({d})|\[(?>(.+?)\]\()(.+?)\)".format(
        d="|".join(
            "".join(rf"\{j}" for j in delim)
            for delim in (
                PRE_DELIM,
                CODE_DELIM,
                STRIKE_DELIM,
                UNDERLINE_DELIM,
                ITALIC_DELIM,
                BOLD_DELIM,
                SPOILER_DELIM,
            )
        )
    )
)

# delimiter → HTML tag (Pyrogram's mapping)
_DELIM_TAGS = {
    BOLD_DELIM: "b",
    ITALIC_DELIM: "i",
    UNDERLINE_DELIM: "u",
    STRIKE_DELIM: "s",
    CODE_DELIM: "code",
    PRE_DELIM: "pre",
    SPOILER_DELIM: "spoiler",
}
_FIXED_WIDTH_DELIMS = (CODE_DELIM, PRE_DELIM)


# What could be markup in a text: brackets, backticks and doubled delimiters
_MARKUP_CHARS_RE = re.compile(r"[\[\]`]|([*_~|-])\1+")
# The character references `escape_markdown` writes, once HTML-escaped
_ESCAPED_REFERENCE_RE = re.compile(
    "&amp;(#(?:{});)".format("|".join(str(ord(char)) for char in "[]`*_~|-"))
)


def escape_markdown(text: str) -> str:
    """HTML ``text`` with what Markdown would read as markup written as
    character references. Every parse mode but DISABLED reads those back as
    plain characters; text without such markup stays the same."""
    return _MARKUP_CHARS_RE.sub(
        lambda match: "".join(f"&#{ord(char)};" for char in match.group()), text
    )


def _time_tag(url: str) -> str | None:
    """The ``<tg-time>`` tag a ``tg://time?unix=…&format=…`` link stands
    for, or None for any other URL."""
    # The text is HTML by now (MARKDOWN escaped it): ``&`` reads ``&amp;``.
    parts = urlsplit(html_module.unescape(url))
    if parts.scheme != "tg" or parts.netloc != "time":
        return None
    query = parse_qs(parts.query)
    unix = html_module.escape(query.get("unix", [""])[0])
    time_format = html_module.escape(query.get("format", [""])[0])
    return f'<tg-time unix="{unix}" format="{time_format}">'


def _whole_url(text: str, start: int, end: int) -> int:
    """Where the URL ``text[start:end]`` of a link really ends: past the
    first ``)`` when that one closes a parenthesis of the URL's own."""
    whole = end
    depth = text.count("(", start, end) - text.count(")", start, end)
    while depth > 0:
        closing = text.find(")", whole + 1)
        if closing == -1 or re.search(r"\s", text[whole:closing]):
            return end  # never balanced: the first ")" it is
        depth += text.count("(", whole, closing) - 1  # the ")" at ``whole``
        whole = closing
    return whole


class _Quotes:
    """Quotes in Markdown past Pyrogram 2.0.106: the lines that start with
    ``marker`` (``>``) and a space, or are just ``marker``. ``**>`` starts an
    expandable one."""

    def __init__(self, marker: str) -> None:
        self.markup = re.compile(
            rf"(^(?:\*\*)?{marker}(?= |$))|{MARKDOWN_RE.pattern}", re.MULTILINE
        )
        self.line = re.compile(rf"{marker}(?: (.*))?(\n|\Z)")

    def read(self, text: str, start: int) -> tuple[str, int, bool] | None:
        """The quote at ``start``: its text, where it ends (before its last
        line break) and whether it is expandable. None if it is rather bold
        text that starts with ``>``."""
        expandable = text.startswith(BOLD_DELIM, start)
        position = first = start + (len(BOLD_DELIM) if expandable else 0)
        lines = []
        line_break = ""
        while match := self.line.match(text, position):
            lines.append(match[1] or "")
            line_break = match[2]
            position = match.end()
        if expandable and text.count(BOLD_DELIM, first, position) % 2:
            return None  # **> text**
        return "\n".join(lines), position - len(line_break), expandable


_QUOTES = _Quotes(">")
_ESCAPED_QUOTES = _Quotes("&gt;")  # in text that was HTML-escaped
_NESTED_MARKUP_RE = re.compile(rf"((?!))|{MARKDOWN_RE.pattern}")  # no quotes, same groups


def _extended_html(text: str, quotes: _Quotes | None) -> str:
    """The HTML for Markdown ``text``, past Pyrogram 2.0.106: its dialect,
    except that a link's text can be formatted and its URL can hold
    parentheses, that a code block on one line has no language, and that
    there are ``quotes``. Those are None inside a quote or a link's text,
    where delimiters without a pair are plain text."""
    markup = _NESTED_MARKUP_RE if quotes is None else quotes.markup
    out: list[str] = []
    # delimiter → where in ``out`` it opened, and what it was
    opened: dict[str, tuple[int, str]] = {}
    is_fixed_width = False
    position = 0

    while match := markup.search(text, position):
        out.append(text[position : match.start()])
        position = match.end()
        quote_start, delim, link_text, url = match.groups()

        if delim in _FIXED_WIDTH_DELIMS:
            is_fixed_width = not is_fixed_width
        elif is_fixed_width:
            out.append(match.group())
            continue

        if quote_start and quotes is not None:
            quote = quotes.read(text, match.start())
            if quote is not None:
                inner, position, expandable = quote
                opening = "<blockquote expandable>" if expandable else "<blockquote>"
                out.append(f"{opening}{_extended_html(inner, None)}</blockquote>")
                continue
            delim = BOLD_DELIM
            position = match.start() + len(delim)

        if link_text:
            end = _whole_url(text, match.start(4), match.end(4))
            url = text[match.start(4) : end]
            position = end + 1
            inner = _extended_html(link_text, None)
            # ![text](tg://time?…) is a date
            time_tag = _time_tag(url) if out[-1].endswith("!") else None
            if time_tag is not None:
                out[-1] = out[-1][:-1]
                out.append(f"{time_tag}{inner}</tg-time>")
            else:
                href = url.replace('"', "&quot;")
                out.append(f'<a href="{href}">{inner}</a>')
            continue

        tag = _DELIM_TAGS[delim]
        if delim in opened:
            del opened[delim]
            out.append(f"</{tag}>")
            continue

        source, opening = delim, f"<{tag}>"
        if delim == PRE_DELIM:
            # The rest of the line is the language, unless the block ends there
            language, newline, _ = text[position:].partition("\n")
            if newline and PRE_DELIM not in language:
                position += len(language)
                source += language
                language = language.replace('"', "&quot;")
                opening = f'<pre language="{language}">'
        opened[delim] = (len(out), source)
        out.append(opening)

    if quotes is None:
        for index, source in opened.values():
            out[index] = source
    out.append(text[position:])
    return "".join(out)


class Markdown:
    """The Markdown stage: converts to HTML, then delegates to :class:`Html`.
    ``extended`` reads the syntax past Pyrogram 2.0.106."""

    def __init__(self, extended: bool = False) -> None:
        self.extended = extended
        self.html = Html(extended)

    async def parse(self, text: str, strict: bool = False) -> dict[str, Any]:
        """``strict`` (ParseMode.MARKDOWN) neutralizes user HTML first — the
        DEFAULT mode parses Markdown *and* HTML together."""
        if strict:
            text = html_module.escape(text)
            if self.extended:
                # the legacy HTML stage unescapes twice, which reads them
                text = _ESCAPED_REFERENCE_RE.sub(r"&\1", text)
        if self.extended:
            return await self.html.parse(
                _extended_html(text, _ESCAPED_QUOTES if strict else _QUOTES)
            )

        delims: set[str] = set()
        is_fixed_width = False
        # The matches index this; ``text`` grows as they are replaced.
        source = text

        for match in re.finditer(MARKDOWN_RE, source):
            start = match.start()
            delim, text_url, url = match.groups()
            full = match.group(0)

            if delim in _FIXED_WIDTH_DELIMS:
                is_fixed_width = not is_fixed_width

            # Inside a code/pre span nothing else is markup — not even links
            # (Pyrogram skips them; the fixed-width delims themselves keep
            # flowing so the span can close again).
            if is_fixed_width and delim not in _FIXED_WIDTH_DELIMS:
                continue

            if text_url:
                text = replace_once(text, full, f'<a href="{url}">{text_url}</a>', start)
                continue

            tag = _DELIM_TAGS.get(delim)
            if tag is None:
                continue

            if delim not in delims:
                delims.add(delim)
                opening = True
            else:
                delims.remove(delim)
                opening = False

            # The whole first line after an opening ``` is the language —
            # even when it is not just a language (Pyrogram consumes it all).
            if delim == PRE_DELIM and opening:
                delim_and_language = text[text.find(PRE_DELIM) :].split("\n")[0]
                language = delim_and_language[len(PRE_DELIM) :]
                text = replace_once(text, delim_and_language, f'<pre language="{language}">', start)
                continue

            text = replace_once(text, delim, f"<{tag}>" if opening else f"</{tag}>", start)

        return await self.html.parse(text)


# ---------------------------------------------------------------------------
# HTML (Pyrogram's tag set; unknown tags are stripped, their text kept)

_MENTION_RE = re.compile(r"tg://user\?id=(\d+)")

# tag → entity type
_TAG_TYPES = {
    "b": "bold",
    "strong": "bold",
    "i": "italic",
    "em": "italic",
    "u": "underline",
    "s": "strikethrough",
    "del": "strikethrough",
    "strike": "strikethrough",
    "blockquote": "blockquote",
    "code": "code",
    "pre": "pre",
    "spoiler": "spoiler",
}

# the Bot API's names for the same, past Pyrogram 2.0.106
_EXTENDED_TAG_TYPES = {
    "ins": "underline",
    "tg-spoiler": "spoiler",
}

_LANGUAGE_CLASS = "language-"


class _EntityTagParser(StdlibHTMLParser):
    """Collects entities from HTML markup on the surrogate-augmented text;
    ``extended`` reads the tags past Pyrogram 2.0.106."""

    def __init__(self, extended: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self.extended = extended
        self.text = ""
        self.entities: list[dict[str, Any]] = []
        # open entities per literal tag name — <b>…</strong> does not pair
        self.tag_entities: dict[str, list[dict[str, Any]]] = {}

    def _extended_entity(self, tag: str, attrs: dict[str, Any]) -> dict[str, Any] | None:
        """The entity a tag past Pyrogram 2.0.106 opens; None for the others.
        One of type None formats nothing: it only pairs with its closing tag."""
        entity: dict[str, Any] = {"type": None, "offset": len(self.text), "length": 0}
        classes = (attrs.get("class") or "").split()
        if tag in _EXTENDED_TAG_TYPES:
            entity["type"] = _EXTENDED_TAG_TYPES[tag]
        elif tag == "span":
            if "tg-spoiler" in classes:
                entity["type"] = "spoiler"
        elif tag == "tg-emoji":
            emoji_id = attrs.get("emoji-id")
            if not emoji_id or not emoji_id.isdecimal():
                raise ValueError("<tg-emoji> needs an emoji-id attribute holding a custom emoji id")
            entity["type"] = "custom_emoji"
            entity["custom_emoji_id"] = int(emoji_id)
        elif tag == "code" and self.tag_entities.get("pre"):
            # <pre><code class="language-…">: one block, not code inside it
            pre = self.tag_entities["pre"][-1]
            if not pre["length"] and not pre["language"]:
                pre["language"] = next(
                    (
                        name.removeprefix(_LANGUAGE_CLASS)
                        for name in classes
                        if name.startswith(_LANGUAGE_CLASS)
                    ),
                    "",
                )
        else:
            return None
        return entity

    def handle_starttag(self, tag, attrs) -> None:
        attrs = dict(attrs)

        extended = self._extended_entity(tag, attrs) if self.extended else None
        if extended is not None:
            entity = extended
        elif tag in _TAG_TYPES:
            entity = {"type": _TAG_TYPES[tag], "offset": len(self.text), "length": 0}
            if tag == "blockquote" and self.extended and "expandable" in attrs:
                entity["type"] = "expandable_blockquote"
            if tag == "pre":
                # always present, possibly empty (Pyrogram's own parser does)
                entity["language"] = attrs.get("language", "")
        elif tag == "a":
            url = attrs.get("href") or ""
            mention = _MENTION_RE.match(url)
            if mention:
                entity = {
                    "type": "text_mention",
                    "offset": len(self.text),
                    "length": 0,
                    "user_id": int(mention.group(1)),
                }
            else:
                entity = {
                    "type": "text_link",
                    "offset": len(self.text),
                    "length": 0,
                    "url": url,
                }
        elif tag == "emoji":
            emoji_id = attrs.get("id")
            if emoji_id is None:
                # Pyrogram's parser raises on a missing id too
                raise TypeError("<emoji> needs an id attribute")
            entity = {
                "type": "custom_emoji",
                "offset": len(self.text),
                "length": 0,
                "custom_emoji_id": int(emoji_id),
            }
        elif tag == "tg-time" and self.extended:
            unix = attrs.get("unix")
            if not unix or not unix.lstrip("-").isdigit():
                raise ValueError("<tg-time> needs a unix attribute holding a Unix time")
            entity = {
                "type": "date_time",
                "offset": len(self.text),
                "length": 0,
                "unix_time": int(unix),
                "date_time_format": attrs.get("format") or "",
            }
        else:
            # unknown tags: stripped, their inner text kept
            return

        self.tag_entities.setdefault(tag, []).append(entity)

    def handle_data(self, data) -> None:
        # The double-unescape quirk: convert_charrefs already decoded once,
        # Pyrogram unescapes the data again (so "&amp;lt;" ends up as "<").
        if not self.extended:
            data = html_module.unescape(data)
        for stack in self.tag_entities.values():
            for entity in stack:
                entity["length"] += len(data)
        self.text += data

    def handle_endtag(self, tag) -> None:
        stack = self.tag_entities.get(tag)
        if not stack:
            # an unmatched closing tag is ignored (Pyrogram logs and moves on)
            return
        self.entities.append(stack.pop())
        if not stack:
            self.tag_entities.pop(tag)


class Html:
    """The HTML stage: the tag parser plus Pyrogram's trimming rules.
    ``extended`` reads the tags past Pyrogram 2.0.106."""

    def __init__(self, extended: bool = False) -> None:
        self.extended = extended

    async def parse(self, text: str) -> dict[str, Any]:
        # Strip whitespace around the outermost tags, keeping the tags
        # (Pyrogram's two regexes).
        text = re.sub(r"^\s*(<[\w<>=\s\"]*>)\s*", r"\1", text)
        text = re.sub(r"\s*(</[\w</>]*>)\s*$", r"\1", text)

        parser = _EntityTagParser(self.extended)
        parser.feed(add_surrogates(text))
        parser.close()

        if parser.tag_entities:
            unclosed = ", ".join(
                f"<{tag}> (x{len(stack)})" for tag, stack in parser.tag_entities.items()
            )
            log.info("Unclosed tags: %s", unclosed)

        # zero-length entities are dropped
        entities = [entity for entity in parser.entities if entity["type"] and entity["length"] > 0]
        entities.sort(key=lambda entity: entity["offset"])

        return {
            "message": remove_surrogates(parser.text),
            "entities": entities or None,
        }


# ---------------------------------------------------------------------------
# Entities → markup (Pyrogram's `unparse`, behind ``Message.text.html`` /
# ``.markdown``), pinned by tests/unparse_corpus.json. Entities that do not
# format (mentions, URLs, hashtags, …) leave the text as it is.

_HTML_TAG_NAMES = {
    MessageEntityType.BOLD: "b",
    MessageEntityType.ITALIC: "i",
    MessageEntityType.UNDERLINE: "u",
    MessageEntityType.STRIKETHROUGH: "s",
    MessageEntityType.SPOILER: "spoiler",
    MessageEntityType.CODE: "code",
    MessageEntityType.BLOCKQUOTE: "blockquote",
}

_MARKDOWN_DELIMS = {
    MessageEntityType.BOLD: BOLD_DELIM,
    MessageEntityType.ITALIC: ITALIC_DELIM,
    MessageEntityType.UNDERLINE: UNDERLINE_DELIM,
    MessageEntityType.STRIKETHROUGH: STRIKE_DELIM,
    MessageEntityType.SPOILER: SPOILER_DELIM,
    MessageEntityType.CODE: CODE_DELIM,
    MessageEntityType.BLOCKQUOTE: PRE_DELIM,  # Pyrogram writes quotes as ```…```
    MessageEntityType.EXPANDABLE_BLOCKQUOTE: PRE_DELIM,
}


_QUOTE_TYPES = (MessageEntityType.BLOCKQUOTE, MessageEntityType.EXPANDABLE_BLOCKQUOTE)


def _mention_url(entity: MessageEntity) -> str:
    return f"tg://user?id={entity.user.id if entity.user is not None else None}"


def _html_tags(entity: MessageEntity, extended: bool) -> tuple[str, str] | None:
    """The opening and closing tag of an entity; None if it does not format.
    Attribute values go out verbatim, as in Pyrogram, unless ``extended``."""

    def attribute(value: str | None) -> str:
        return html_module.escape(value or "") if extended else str(value)

    kind = entity.type
    name = _HTML_TAG_NAMES.get(kind) if kind is not None else None
    if name is not None:
        return f"<{name}>", f"</{name}>"
    if kind == MessageEntityType.PRE:
        language = f' language="{attribute(entity.language)}"' if entity.language else ""
        return f"<pre{language}>", "</pre>"
    if kind == MessageEntityType.TEXT_LINK:
        return f'<a href="{attribute(entity.url)}">', "</a>"
    if kind == MessageEntityType.TEXT_MENTION:
        return f'<a href="{_mention_url(entity)}">', "</a>"
    if kind == MessageEntityType.CUSTOM_EMOJI:
        return f'<emoji id="{entity.custom_emoji_id}">', "</emoji>"
    if kind == MessageEntityType.EXPANDABLE_BLOCKQUOTE:
        return "<blockquote expandable>", "</blockquote>"
    if kind == MessageEntityType.DATE_TIME:
        time_format = entity.date_time_format or ""
        return f'<tg-time unix="{entity.unix_time}" format="{time_format}">', "</tg-time>"
    return None


def _markdown_url(url: str | None) -> str:
    """A link's URL, its parentheses encoded when they would end it early."""
    url = url or ""
    ended = f"{url})"
    balanced = url.count("(") == url.count(")")
    if not balanced or _whole_url(ended, 0, ended.find(")")) != len(url):
        return url.replace("(", "%28").replace(")", "%29")
    return url


def _markdown_delims(entity: MessageEntity, extended: bool) -> tuple[str, str] | None:
    """What opens and closes an entity in Markdown; None if it does not
    format (custom emoji have no Markdown form)."""
    kind = entity.type
    delim = _MARKDOWN_DELIMS.get(kind) if kind is not None else None
    if delim is not None:
        return delim, delim
    if kind == MessageEntityType.PRE:
        return f"{PRE_DELIM}{entity.language or ''}\n", f"\n{PRE_DELIM}"
    if kind == MessageEntityType.TEXT_LINK:
        url = _markdown_url(entity.url) if extended else entity.url
        return "[", f"]({url})"
    if kind == MessageEntityType.TEXT_MENTION:
        return "[", f"]({_mention_url(entity)})"
    if kind == MessageEntityType.DATE_TIME:
        time_format = entity.date_time_format or ""
        return "![", f"](tg://time?unix={entity.unix_time}&format={time_format})"
    return None


def _insert(
    text: str, inserts: list[tuple[int, str]], escape: bool, escape_all: bool = False
) -> str:
    """``text`` with each ``(utf16_position, markup)`` inserted, in the given
    order. With ``escape``, the text between the first and the last insertion
    is HTML-escaped; the text around them stays as it is (Pyrogram's output)
    unless ``escape_all``."""
    text = add_surrogates(text)
    if escape_all:
        inserts = [(0, ""), *inserts, (len(text), "")]
    cursor = inserts[0][0] if inserts else len(text)
    out = [text[:cursor]]
    for position, markup in inserts:
        chunk = text[cursor:position]
        out += [html_module.escape(chunk) if escape else chunk, markup]
        cursor = position
    out.append(text[cursor:])
    return remove_surrogates("".join(out))


def unparse_html(text: str, entities: list[MessageEntity], extended: bool = False) -> str:
    """The HTML that :meth:`Html.parse` reads back as ``text`` with
    ``entities``. Longer entities open first and every entity closes before
    the ones that end with it open. ``extended`` escapes all of the text and
    the attributes, which Pyrogram does not."""
    tagged = [
        (entity, tags) for entity in entities if (tags := _html_tags(entity, extended)) is not None
    ]
    tagged.sort(key=lambda item: -item[0].length)  # stable: list order breaks ties
    tagged.sort(key=lambda item: item[0].offset)
    events: list[tuple[int, int, int, int, str]] = []
    for rank, (entity, (opening, closing)) in enumerate(tagged):
        start, end = entity.offset, entity.offset + entity.length
        events.append((start, 1, rank, 0, opening))
        if end == start:
            events.append((start, 1, rank, 1, closing))  # empty: shut right away
        else:
            events.append((end, 0, -rank, 0, closing))  # innermost closes first
    events.sort(key=lambda event: event[:4])
    return _insert(text, [(event[0], event[4]) for event in events], True, escape_all=extended)


def unparse_markdown(text: str, entities: list[MessageEntity], extended: bool = False) -> str:
    """Pyrogram's Markdown for ``text`` with ``entities``: every delimiter at
    its position, those at the same position in entity order (so nested
    spans that end together close in opening order: ``**a __b**__``).
    Nothing is escaped. ``extended`` writes quotes as oxigram reads them,
    not as code."""
    if extended:
        return _unparse_quotes(text, entities)
    return _unparse_spans(text, entities, extended=False)


def _unparse_quotes(text: str, entities: list[MessageEntity]) -> str:
    """Markdown with each quote's lines marked. A quote takes whole lines, so
    a line break is added where one starts or ends inside a line, and between
    two quotes that would read back as one."""
    text = add_surrogates(text)
    quotes = sorted((e for e in entities if e.type in _QUOTE_TYPES), key=lambda e: e.offset)
    others = [e for e in entities if e.type not in _QUOTE_TYPES]

    def spans(start: int, end: int) -> str:
        """``text[start:end]`` with the part of every entity that is in it."""
        inside = []
        for entity in others:
            first = max(entity.offset, start)
            length = min(entity.offset + entity.length, end) - first
            if length > 0:
                part = copy(entity)
                part.offset, part.length = first - start, length
                inside.append(part)
        return _unparse_spans(remove_surrogates(text[start:end]), inside, extended=True)

    out = ""
    cursor = 0
    after_quote = False
    for quote in quotes:
        start, end = quote.offset, quote.offset + quote.length
        if start < cursor or end <= start:
            continue  # quotes do not nest
        # a line break before the quote stays out of the spans: a delimiter
        # after it would be at the start of the quote's line
        has_break = start > cursor and text[start - 1] == "\n"
        out += spans(cursor, start - has_break)
        is_expandable = quote.type == MessageEntityType.EXPANDABLE_BLOCKQUOTE
        if start > 0 and (has_break or not out.endswith("\n")):
            out += "\n"
        if after_quote and start == cursor and not is_expandable:
            out += "\n"
        lines = spans(start, end).split("\n")
        out += (BOLD_DELIM if is_expandable else "") + "\n".join(f"> {line}" for line in lines)
        cursor = end
        after_quote = True
        if cursor < len(text):
            out += "\n"
            cursor += text[cursor] == "\n"
    return out + spans(cursor, len(text))


def _unparse_spans(text: str, entities: list[MessageEntity], extended: bool) -> str:
    """Markdown with every entity's delimiters around it."""
    inserts: list[tuple[int, str]] = []
    for entity in entities:
        delims = _markdown_delims(entity, extended)
        if delims is not None:
            inserts.append((entity.offset, delims[0]))
            inserts.append((entity.offset + entity.length, delims[1]))
    inserts.sort(key=lambda insert: insert[0])  # stable
    return _insert(text, inserts, escape=False)


# ---------------------------------------------------------------------------
# The dispatcher (Pyrogram's `Parser`)

_MODE_MARKDOWN = {ParseMode.DEFAULT, ParseMode.MARKDOWN}


class Parser:
    """Parse text into (message, entities) with a client's default mode.

    The syntax past Pyrogram 2.0.106 is read for clients created from
    ``oxigram``; ``extended`` overrides that."""

    def __init__(self, client: Client | None = None, extended: bool | None = None) -> None:
        self.client = client
        if extended is None:
            extended = client is not None and not is_legacy(client)
        self.markdown = Markdown(extended)
        self.html = Html(extended)

    async def parse(self, text: Any, mode: ParseMode | None = None) -> dict[str, Any]:
        text = str(text if text else "").strip()

        mode = mode or (self.client.parse_mode if self.client else None) or ParseMode.DEFAULT

        if mode in _MODE_MARKDOWN:
            parsed = await self.markdown.parse(text, strict=mode == ParseMode.MARKDOWN)
        elif mode == ParseMode.HTML:
            parsed = await self.html.parse(text)
        elif mode == ParseMode.DISABLED:
            return {"message": text, "entities": None}
        else:
            raise ValueError(f'Invalid parse mode "{mode}"')
        if self.client is not None and parsed["entities"]:
            parsed["entities"] = await self._known_mentions(parsed["entities"]) or None
        return parsed

    async def _known_mentions(self, entities: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """``entities`` without the mentions of users the session cannot
        resolve: Telegram would reject the message for them, so Pyrogram
        drops them and keeps their text plain."""
        from .errors import PeerIdInvalid

        assert self.client is not None
        kept = []
        for entity in entities:
            if entity["type"] == "text_mention":
                try:
                    await self.client.resolve_peer(entity["user_id"])
                except PeerIdInvalid:
                    continue
            kept.append(entity)
        return kept

    @staticmethod
    def unparse(
        text: str, entities: list[MessageEntity] | None, is_html: bool, extended: bool = False
    ) -> str:
        """``text`` with ``entities`` written back as HTML or Markdown:
        Pyrogram's output, or with ``extended`` what oxigram's own clients
        read back as the same text."""
        if is_html:
            return unparse_html(text, list(entities or []), extended)
        return unparse_markdown(text, list(entities or []), extended)


__all__ = [
    "Html",
    "Markdown",
    "Parser",
    "add_surrogates",
    "escape_markdown",
    "remove_surrogates",
    "unparse_html",
    "unparse_markdown",
]
