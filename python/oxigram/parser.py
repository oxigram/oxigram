"""Pyrogram 2.0.106's parse-mode dialect (M2 conformance, see DESIGN.md §4.5).

A clean-room reimplementation of the observable behavior: the same combined
Markdown+HTML default mode, the same strict-Markdown/HTML/disabled modes, the
same entity types and offsets (UTF-16 code units), and the same quirks —
``--`` underline, ``__`` italic, a ```` ```lang ```` first line consumed whole
as the pre language, no backslash escaping in Markdown, the HTML double
unescape, unknown tags stripped, unclosed tags dropped.

The behavior is pinned against real Pyrogram by the golden corpus
``tests/parse_mode_corpus.json`` (generated from its parser, no code copied).
"""

from __future__ import annotations

import html as html_module
import logging
import re
from html.parser import HTMLParser as StdlibHTMLParser
from typing import TYPE_CHECKING, Any

from .enums import ParseMode

if TYPE_CHECKING:
    from .client import Client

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

MARKDOWN_RE = re.compile(
    r"({d})|\[(.+?)\]\((.+?)\)".format(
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


class Markdown:
    """The Markdown stage: converts to HTML, then delegates to :class:`Html`."""

    def __init__(self) -> None:
        self.html = Html()

    async def parse(self, text: str, strict: bool = False) -> dict[str, Any]:
        """``strict`` (ParseMode.MARKDOWN) neutralizes user HTML first — the
        DEFAULT mode parses Markdown *and* HTML together."""
        if strict:
            text = html_module.escape(text)

        delims: set[str] = set()
        is_fixed_width = False

        for match in re.finditer(MARKDOWN_RE, text):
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


class _EntityTagParser(StdlibHTMLParser):
    """Collects entities from HTML markup on the surrogate-augmented text."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text = ""
        self.entities: list[dict[str, Any]] = []
        # open entities per literal tag name — <b>…</strong> does not pair
        self.tag_entities: dict[str, list[dict[str, Any]]] = {}

    def handle_starttag(self, tag, attrs) -> None:
        attrs = dict(attrs)

        if tag in _TAG_TYPES:
            entity = {"type": _TAG_TYPES[tag], "offset": len(self.text), "length": 0}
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
        else:
            # unknown tags: stripped, their inner text kept
            return

        self.tag_entities.setdefault(tag, []).append(entity)

    def handle_data(self, data) -> None:
        # The double-unescape quirk: convert_charrefs already decoded once,
        # Pyrogram unescapes the data again (so "&lt;" ends up as "<").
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
    """The HTML stage: the tag parser plus Pyrogram's trimming rules."""

    async def parse(self, text: str) -> dict[str, Any]:
        # Strip whitespace around the outermost tags, keeping the tags
        # (Pyrogram's two regexes).
        text = re.sub(r"^\s*(<[\w<>=\s\"]*>)\s*", r"\1", text)
        text = re.sub(r"\s*(</[\w</>]*>)\s*$", r"\1", text)

        parser = _EntityTagParser()
        parser.feed(add_surrogates(text))
        parser.close()

        if parser.tag_entities:
            unclosed = ", ".join(
                f"<{tag}> (x{len(stack)})" for tag, stack in parser.tag_entities.items()
            )
            log.info("Unclosed tags: %s", unclosed)

        # zero-length entities are dropped
        entities = [entity for entity in parser.entities if entity["length"] > 0]
        entities.sort(key=lambda entity: entity["offset"])

        return {
            "message": remove_surrogates(parser.text),
            "entities": entities or None,
        }


# ---------------------------------------------------------------------------
# The dispatcher (Pyrogram's `Parser`)

_MODE_MARKDOWN = {ParseMode.DEFAULT, ParseMode.MARKDOWN}


class Parser:
    """Parse text into (message, entities) with a client's default mode."""

    def __init__(self, client: Client | None = None) -> None:
        self.client = client
        self.markdown = Markdown()
        self.html = Html()

    async def parse(self, text: Any, mode: ParseMode | None = None) -> dict[str, Any]:
        text = str(text if text else "").strip()

        mode = mode or (self.client.parse_mode if self.client else None) or ParseMode.DEFAULT

        if mode in _MODE_MARKDOWN:
            # DEFAULT parses the combined dialect (Markdown + HTML);
            # MARKDOWN is strict — user HTML is neutralized first.
            return await self.markdown.parse(text, strict=mode == ParseMode.MARKDOWN)
        if mode == ParseMode.HTML:
            return await self.html.parse(text)
        if mode == ParseMode.DISABLED:
            return {"message": text, "entities": None}
        raise ValueError(f'Invalid parse mode "{mode}"')


__all__ = ["Html", "Markdown", "Parser", "add_surrogates", "remove_surrogates"]
