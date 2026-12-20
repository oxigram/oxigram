"""Rich messages to send, past Pyrogram 2.0.106: :class:`InputRichMessage`
(for :meth:`Client.send_rich_message` and the rich message edits), the
blocks it can be built from (:class:`InputRichBlock` and its kinds), and the
media its Markdown or HTML can name (:class:`InputRichMessageMedia`)."""

from __future__ import annotations

from typing import Any, ClassVar

from .input_media import (
    InputMedia,
    InputMediaAnimation,
    InputMediaAudio,
    InputMediaDocument,
    InputMediaPhoto,
    InputMediaVideo,
    InputMediaVoiceNote,
)
from .location import Location
from .object import Object
from .rich_message import RichBlockCaption, RichBlockTableCell
from .rich_text import _NATIVE, RichMessageButton, RichText, _RichObject


def _media_native(expected: str):
    """How a media block's ``InputMedia*`` is sent: as its index in the
    media list beside the message, which holds its ``(media, thumb, meta)``
    tuple, as album members are sent."""

    def native(descriptor: Any, media: list[Any] | None) -> int:
        kind = getattr(descriptor, "_kind", "")
        if kind != expected:
            raise ValueError(
                f"{type(descriptor).__name__} can't go in a {expected} block of a rich message"
            )
        if media is None:
            raise ValueError("media can't go here")
        return _add_media(descriptor, media)

    return native


def _add_media(descriptor: InputMedia, media: list[Any]) -> int:
    from ..client.methods._inputs import _normalize_media_input, _normalize_thumb

    value, file_name = _normalize_media_input(descriptor.media, None, descriptor._kind)
    meta = {**descriptor._to_native_meta(), "file_name": file_name}
    # a photo, video or animation covers its preview with a spoiler
    if getattr(descriptor, "has_spoiler", None):
        meta["has_spoiler"] = True
    media.append((value, _normalize_thumb(getattr(descriptor, "thumb", None)), meta))
    return len(media) - 1


class InputRichBlock(_RichObject):
    """A block of a rich message to send: the base of the ``InputRichBlock*`` kinds.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): The kind of block, such as ``"paragraph"`` or ``"table"``.
    """

    type: ClassVar[str] = ""


class InputRichBlockListItem(_RichObject):
    """An item of a list to send (:class:`InputRichBlockList`).

    Give every item of an ordered list a label ``type``; the items of an
    unordered list have none.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        blocks (list[InputRichBlock]): The item's content.
        has_checkbox (bool): Pass ``True`` to give the item a checkbox.
        is_checked (bool): Pass ``True`` to check the item's checkbox.
        value (int): In an ordered list, the number of the item's label.
            Left out, it counts on from the previous item's (from 1).
        type (str): In an ordered list, the kind of the item's label:
            ``"a"`` or ``"A"`` (lowercase or uppercase letters), ``"i"`` or
            ``"I"`` (lowercase or uppercase Roman numerals), or ``"1"``
            (numbers).
    """

    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("blocks", "iblocks"),
        ("has_checkbox", "flag"),
        ("is_checked", "flag"),
        ("value", "int"),
        ("type", "str"),
    )

    def __init__(
        self,
        blocks: list[InputRichBlock],
        has_checkbox: bool | None = None,
        is_checked: bool | None = None,
        value: int | None = None,
        type: str | None = None,
    ) -> None:
        self.blocks = blocks
        self.has_checkbox = has_checkbox
        self.is_checked = is_checked
        self.value = value
        self.type = type


class InputRichMessageMedia(Object):
    """A file that the Markdown or HTML of a rich message names
    (:attr:`InputRichMessage.media`).

    The text names it by a ``tg://photo?id=<id>``, ``tg://video?id=<id>``,
    ``tg://audio?id=<id>`` or ``tg://document?id=<id>`` link, in place of an
    HTTP(S) URL.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The id the links use: 1 to 64 characters, letters, digits,
            ``_`` and ``-`` only.
        media (InputMedia): The file: an :class:`InputMediaPhoto`,
            :class:`InputMediaVideo`, :class:`InputMediaAnimation`,
            :class:`InputMediaAudio`, :class:`InputMediaVoiceNote` or
            :class:`InputMediaDocument`. Only the file and its properties
            are used.
    """

    def __init__(self, id: str, media: InputMedia) -> None:
        self.id = id
        self.media = media


class InputRichMessage(Object):
    """A rich message to send: text structured in blocks, with headings,
    lists, tables, media, quotations, formulas and more.

    Give exactly one of ``markdown``, ``html`` and ``blocks``. Telegram
    parses ``markdown`` and ``html`` itself, in its rich dialects (a GitHub
    flavored Markdown with HTML in it, and an HTML with Telegram's own tags):
    see the Bot API's rich message formatting options. Media in them is
    given by an HTTP(S) URL, or by a ``tg://photo?id=...`` link to one of
    ``media``. ``blocks`` builds the message from :class:`InputRichBlock`
    objects instead.

    URLs, email addresses, mentions, hashtags, cashtags, bot commands, phone
    and bank card numbers are found in the text, unless
    ``skip_entity_detection`` is set. A rich message holds up to 32768
    characters, 500 blocks, 16 levels of nesting, 50 media and 20 table
    columns.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        markdown (str): The message, in rich Markdown.
        html (str): The message, in rich HTML.
        blocks (list[InputRichBlock]): The message, as blocks.
        media (list[InputRichMessageMedia]): The files ``markdown`` or
            ``html`` name by ``tg://photo?id=``, ``tg://video?id=``,
            ``tg://audio?id=`` and ``tg://document?id=`` links.
        is_rtl (bool): Pass ``True`` to show the message right-to-left.
        skip_entity_detection (bool): Pass ``True`` to find no URLs,
            mentions, hashtags and the like in the text.

    Example:
        ```python
        from oxigram.types import InputRichMessage

        await app.send_rich_message(
            chat_id,
            InputRichMessage(markdown="# Report\\n\\n- **42** issues closed\\n- $E = mc^2$"),
        )
        ```
    """

    def __init__(
        self,
        *,
        markdown: str | None = None,
        html: str | None = None,
        blocks: list[InputRichBlock] | None = None,
        media: list[InputRichMessageMedia] | None = None,
        is_rtl: bool | None = None,
        skip_entity_detection: bool | None = None,
    ) -> None:
        self.markdown = markdown
        self.html = html
        self.blocks = blocks
        self.media = media
        self.is_rtl = is_rtl
        self.skip_entity_detection = skip_entity_detection

    def _to_native(self) -> tuple[dict[str, Any], list[Any]]:
        """The message as the core takes it, and the ``(media, thumb,
        meta)`` tuple of each file it names (by index)."""
        sources = [self.markdown, self.html, self.blocks]
        if sum(source is not None for source in sources) != 1:
            raise ValueError("a rich message needs exactly one of markdown, html and blocks")
        media: list[Any] = []
        out: dict[str, Any] = {
            "is_rtl": bool(self.is_rtl),
            "skip_entity_detection": bool(self.skip_entity_detection),
        }
        if self.blocks is not None:
            out["blocks"] = [block._to_native(media) for block in self.blocks]
        else:
            if self.markdown is not None:
                out["markdown"] = self.markdown
            else:
                out["html"] = self.html
            out["media"] = [
                {"id": item.id, "media": _add_media(item.media, media)} for item in self.media or []
            ]
        return out, media

    def __repr__(self) -> str:
        if self.blocks is not None:
            return f"InputRichMessage(blocks={self.blocks!r})"
        if self.html is not None:
            return f"InputRichMessage(html={self.html!r})"
        return f"InputRichMessage(markdown={self.markdown!r})"


class InputRichBlockParagraph(InputRichBlock):
    """A paragraph (HTML's ``<p>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"paragraph"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "paragraph"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class InputRichBlockSectionHeading(InputRichBlock):
    """A section heading (HTML's ``<h1>`` to ``<h6>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"heading"``.
        text (str | list | RichText): The text.
        size (int): The heading's size, 1 (largest) to 6 (smallest).
    """

    type: ClassVar[str] = "heading"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("size", "int"),
    )

    def __init__(self, text: str | list[Any] | RichText, size: int) -> None:
        self.text = text
        self.size = size


class InputRichBlockPreformatted(InputRichBlock):
    """A preformatted block, such as code (HTML's ``<pre>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"pre"``.
        text (str | list | RichText): The text.
        language (str): The programming language of the text. ``None`` for none.
    """

    type: ClassVar[str] = "pre"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("language", "str"),
    )

    def __init__(self, text: str | list[Any] | RichText, language: str | None = None) -> None:
        self.text = text
        self.language = language


class InputRichBlockFooter(InputRichBlock):
    """A footer (HTML's ``<footer>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"footer"``.
        text (str | list | RichText): The text.
    """

    type: ClassVar[str] = "footer"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


class InputRichBlockDivider(InputRichBlock):
    """A divider (HTML's ``<hr/>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"divider"``.
    """

    type: ClassVar[str] = "divider"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = ()

    def __init__(self) -> None:
        pass


class InputRichBlockMathematicalExpression(InputRichBlock):
    """A mathematical expression on a block of its own.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"mathematical_expression"``.
        expression (str): The expression, in LaTeX.
    """

    type: ClassVar[str] = "mathematical_expression"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("expression", "str"),)

    def __init__(self, expression: str) -> None:
        self.expression = expression


class InputRichBlockAnchor(InputRichBlock):
    """An anchor that links in the same message can point at.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"anchor"``.
        name (str): The anchor's name.
    """

    type: ClassVar[str] = "anchor"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("name", "str"),)

    def __init__(self, name: str) -> None:
        self.name = name


class InputRichBlockList(InputRichBlock):
    """A list (HTML's ``<ul>`` or ``<ol>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"list"``.
        items (list[InputRichBlockListItem]): The list's items.
    """

    type: ClassVar[str] = "list"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("items", "iitems"),)

    def __init__(self, items: list[InputRichBlockListItem]) -> None:
        self.items = items


class InputRichBlockBlockQuotation(InputRichBlock):
    """A block quotation (HTML's ``<blockquote>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"blockquote"``.
        blocks (list[InputRichBlock]): The quoted blocks.
        credit (str | list | RichText): Who the quote is by (HTML's ``<cite>``).
            ``None`` for none.
    """

    type: ClassVar[str] = "blockquote"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("blocks", "iblocks"),
        ("credit", "rt"),
    )

    def __init__(
        self,
        blocks: list[InputRichBlock],
        credit: str | list[Any] | RichText | None = None,
    ) -> None:
        self.blocks = blocks
        self.credit = credit


class InputRichBlockExpandableBlockQuotation(InputRichBlock):
    """A block quotation that can be expanded and collapsed again.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"expandable_blockquote"``.
        blocks (list[InputRichBlock]): The quoted blocks.
        credit (str | list | RichText): Who the quote is by (HTML's ``<cite>``).
            ``None`` for none.
    """

    type: ClassVar[str] = "expandable_blockquote"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("blocks", "iblocks"),
        ("credit", "rt"),
    )

    def __init__(
        self,
        blocks: list[InputRichBlock],
        credit: str | list[Any] | RichText | None = None,
    ) -> None:
        self.blocks = blocks
        self.credit = credit


class InputRichBlockPullQuotation(InputRichBlock):
    """A quotation with centered text (HTML's ``<aside>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"pullquote"``.
        text (str | list | RichText): The quoted text.
        credit (str | list | RichText): Who the quote is by (HTML's ``<cite>``).
            ``None`` for none.
    """

    type: ClassVar[str] = "pullquote"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("credit", "rt"),
    )

    def __init__(
        self,
        text: str | list[Any] | RichText,
        credit: str | list[Any] | RichText | None = None,
    ) -> None:
        self.text = text
        self.credit = credit


class InputRichBlockCollage(InputRichBlock):
    """A collage of media blocks.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"collage"``.
        blocks (list[InputRichBlock]): The collage's blocks.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "collage"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("blocks", "iblocks"),
        ("caption", "caption"),
    )

    def __init__(
        self,
        blocks: list[InputRichBlock],
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.blocks = blocks
        self.caption = caption


class InputRichBlockSlideshow(InputRichBlock):
    """A slideshow of media blocks.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"slideshow"``.
        blocks (list[InputRichBlock]): The slideshow's blocks.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "slideshow"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("blocks", "iblocks"),
        ("caption", "caption"),
    )

    def __init__(
        self,
        blocks: list[InputRichBlock],
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.blocks = blocks
        self.caption = caption


class InputRichBlockTable(InputRichBlock):
    """A table (HTML's ``<table>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"table"``.
        cells (list[list[RichBlockTableCell]]): The table's cells, row by row.
        is_bordered (bool): Pass ``True`` if the table has borders.
        is_striped (bool): Pass ``True`` if the table's rows are striped.
        is_compact (bool): Pass ``True`` if the table's cells have smaller padding.
        caption (str | list | RichText): The table's caption. ``None`` for none.
    """

    type: ClassVar[str] = "table"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("cells", "cells"),
        ("is_bordered", "flag"),
        ("is_striped", "flag"),
        ("is_compact", "flag"),
        ("caption", "rt"),
    )

    def __init__(
        self,
        cells: list[list[RichBlockTableCell]],
        is_bordered: bool | None = None,
        is_striped: bool | None = None,
        is_compact: bool | None = None,
        caption: str | list[Any] | RichText | None = None,
    ) -> None:
        self.cells = cells
        self.is_bordered = is_bordered
        self.is_striped = is_striped
        self.is_compact = is_compact
        self.caption = caption


class InputRichBlockDetails(InputRichBlock):
    """A block that shows its content when expanded (HTML's ``<details>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"details"``.
        summary (str | list | RichText): What the block shows while collapsed.
        blocks (list[InputRichBlock]): The blocks it shows when expanded.
        is_open (bool): Pass ``True`` if the block is expanded at first.
    """

    type: ClassVar[str] = "details"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("summary", "rt"),
        ("blocks", "iblocks"),
        ("is_open", "flag"),
    )

    def __init__(
        self,
        summary: str | list[Any] | RichText,
        blocks: list[InputRichBlock],
        is_open: bool | None = None,
    ) -> None:
        self.summary = summary
        self.blocks = blocks
        self.is_open = is_open


class InputRichBlockMap(InputRichBlock):
    """A map.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"map"``.
        location (Location): The point the map centers on.
        zoom (int): The map's zoom level, 0-24.
        width (int): The map's width, 0-10000.
        height (int): The map's height, 0-10000.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "map"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("location", "location"),
        ("zoom", "int"),
        ("width", "int"),
        ("height", "int"),
        ("caption", "caption"),
    )

    def __init__(
        self,
        location: Location,
        zoom: int | None = None,
        width: int | None = None,
        height: int | None = None,
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.location = location
        self.zoom = zoom
        self.width = width
        self.height = height
        self.caption = caption


class InputRichBlockButtons(InputRichBlock):
    """A row of buttons.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"buttons"``.
        buttons (list[RichMessageButton]): The buttons, 1 to 8.
        align (str): How the buttons are aligned: ``"left"``, ``"center"`` or
            ``"right"``. ``None`` for the default.
    """

    type: ClassVar[str] = "buttons"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("buttons", "buttons"),
        ("align", "str"),
    )

    def __init__(self, buttons: list[RichMessageButton], align: str | None = None) -> None:
        self.buttons = buttons
        self.align = align


class InputRichBlockAnimation(InputRichBlock):
    """A block with an animation.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"animation"``.
        animation (InputMediaAnimation): The animation. Its caption is ignored.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "animation"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("animation", "in_animation"),
        ("caption", "caption"),
    )

    def __init__(
        self,
        animation: InputMediaAnimation,
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.animation = animation
        self.caption = caption


class InputRichBlockAudio(InputRichBlock):
    """A block with a music file.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"audio"``.
        audio (InputMediaAudio): The audio. Its caption is ignored.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "audio"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("audio", "in_audio"),
        ("caption", "caption"),
    )

    def __init__(self, audio: InputMediaAudio, caption: RichBlockCaption | None = None) -> None:
        self.audio = audio
        self.caption = caption


class InputRichBlockDocument(InputRichBlock):
    """A block with a general file.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"document"``.
        document (InputMediaDocument): The file. Its caption is ignored.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "document"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("document", "in_document"),
        ("caption", "caption"),
    )

    def __init__(
        self,
        document: InputMediaDocument,
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.document = document
        self.caption = caption


class InputRichBlockPhoto(InputRichBlock):
    """A block with a photo.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"photo"``.
        photo (InputMediaPhoto): The photo. Its caption is ignored.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "photo"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("photo", "in_photo"),
        ("caption", "caption"),
    )

    def __init__(self, photo: InputMediaPhoto, caption: RichBlockCaption | None = None) -> None:
        self.photo = photo
        self.caption = caption


class InputRichBlockVideo(InputRichBlock):
    """A block with a video.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"video"``.
        video (InputMediaVideo): The video. Its caption is ignored.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "video"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("video", "in_video"),
        ("caption", "caption"),
    )

    def __init__(self, video: InputMediaVideo, caption: RichBlockCaption | None = None) -> None:
        self.video = video
        self.caption = caption


class InputRichBlockVoiceNote(InputRichBlock):
    """A block with a voice note.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"voice_note"``.
        voice_note (InputMediaVoiceNote): The voice note. Its caption is ignored.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "voice_note"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("voice_note", "in_voice"),
        ("caption", "caption"),
    )

    def __init__(
        self,
        voice_note: InputMediaVoiceNote,
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.voice_note = voice_note
        self.caption = caption


class InputRichBlockThinking(InputRichBlock):
    """A "Thinking…" placeholder, for message drafts only (:meth:`Client.send_rich_message_draft`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"thinking"``.
        text (str | list | RichText): The placeholder's text.
    """

    type: ClassVar[str] = "thinking"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"),)

    def __init__(self, text: str | list[Any] | RichText) -> None:
        self.text = text


_NATIVE.update(
    iblocks=lambda blocks, media: [block._to_native(media) for block in blocks],
    iitems=lambda items, media: [item._to_native(media) for item in items],
    in_animation=_media_native("animation"),
    in_audio=_media_native("audio"),
    in_document=_media_native("document"),
    in_photo=_media_native("photo"),
    in_video=_media_native("video"),
    in_voice=_media_native("voice"),
)

__all__ = [
    "InputRichBlock",
    "InputRichBlockAnchor",
    "InputRichBlockAnimation",
    "InputRichBlockAudio",
    "InputRichBlockBlockQuotation",
    "InputRichBlockButtons",
    "InputRichBlockCollage",
    "InputRichBlockDetails",
    "InputRichBlockDivider",
    "InputRichBlockDocument",
    "InputRichBlockExpandableBlockQuotation",
    "InputRichBlockFooter",
    "InputRichBlockList",
    "InputRichBlockListItem",
    "InputRichBlockMap",
    "InputRichBlockMathematicalExpression",
    "InputRichBlockParagraph",
    "InputRichBlockPhoto",
    "InputRichBlockPreformatted",
    "InputRichBlockPullQuotation",
    "InputRichBlockSectionHeading",
    "InputRichBlockSlideshow",
    "InputRichBlockTable",
    "InputRichBlockThinking",
    "InputRichBlockVideo",
    "InputRichBlockVoiceNote",
    "InputRichMessage",
    "InputRichMessageMedia",
]
