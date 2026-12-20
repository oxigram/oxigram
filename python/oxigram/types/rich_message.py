"""Rich messages, past Pyrogram 2.0.106: :class:`RichMessage`
(``Message.rich_message``), the structured messages bots stream AI replies
with, and the blocks it is built from (:class:`RichBlock` and its kinds)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, ClassVar

from .location import Location
from .media import Animation, Audio, Document, Video, Voice
from .object import Object
from .photo import Photo
from .rich_text import _NATIVE, _PARSERS, RichMessageButton, RichText, _RichObject

if TYPE_CHECKING:
    from ..client import Client


class RichBlockCaption(_RichObject):
    """The caption of a rich message block.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        text (str | list | RichText): The caption.
        credit (str | list | RichText): Who the content is by (HTML's
            ``<cite>``). ``None`` for none.
    """

    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("text", "rt"), ("credit", "rt"))

    def __init__(
        self, text: str | list[Any] | RichText, credit: str | list[Any] | RichText | None = None
    ) -> None:
        self.text = text
        self.credit = credit


class RichBlockTableCell(_RichObject):
    """A cell of a table (:class:`RichBlockTable`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        text (str | list | RichText): The cell's text, inline formatting
            only. ``None`` for an invisible cell.
        is_header (bool): ``True`` if the cell is a header cell.
        colspan (int): How many columns the cell spans, when more than one.
        rowspan (int): How many rows the cell spans, when more than one.
        align (str): How the cell's content is aligned horizontally:
            ``"left"`` (the default when sending), ``"center"`` or ``"right"``.
        valign (str): How the cell's content is aligned vertically:
            ``"top"`` (the default when sending), ``"middle"`` or ``"bottom"``.
    """

    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("text", "rt"),
        ("is_header", "flag"),
        ("colspan", "int"),
        ("rowspan", "int"),
        ("align", "str"),
        ("valign", "str"),
    )

    def __init__(
        self,
        text: str | list[Any] | RichText | None = None,
        *,
        is_header: bool | None = None,
        colspan: int | None = None,
        rowspan: int | None = None,
        align: str | None = "left",
        valign: str | None = "top",
    ) -> None:
        self.text = text
        self.is_header = is_header
        self.colspan = colspan
        self.rowspan = rowspan
        self.align = align
        self.valign = valign


class RichBlock(_RichObject):
    """A block of a rich message: the base of the ``RichBlock*`` kinds.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): The kind of block, such as ``"paragraph"`` or ``"table"``.
    """

    type: ClassVar[str] = ""


class RichBlockListItem(_RichObject):
    """An item of a list (:class:`RichBlockList`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        label (str): The item's label, such as ``"•"`` or ``"3."``.
        blocks (list[RichBlock]): The item's content.
        has_checkbox (bool): ``True`` if the item has a checkbox.
        is_checked (bool): ``True`` if the item's checkbox is checked.
        value (int): In an ordered list, the number of the item's label.
        type (str): In an ordered list, the kind of the item's label:
            ``"a"`` or ``"A"`` (lowercase or uppercase letters), ``"i"`` or
            ``"I"`` (lowercase or uppercase Roman numerals), or ``"1"``
            (numbers).
    """

    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("label", "str"),
        ("blocks", "blocks"),
        ("has_checkbox", "flag"),
        ("is_checked", "flag"),
        ("value", "int"),
        ("type", "str"),
    )

    def __init__(
        self,
        label: str,
        blocks: list[RichBlock],
        has_checkbox: bool | None = None,
        is_checked: bool | None = None,
        value: int | None = None,
        type: str | None = None,
    ) -> None:
        self.label = label
        self.blocks = blocks
        self.has_checkbox = has_checkbox
        self.is_checked = is_checked
        self.value = value
        self.type = type


class RichMessage(Object):
    """A rich message (``Message.rich_message``): text structured in blocks,
    with headings, lists, tables, media, quotations, formulas and more.

    Bots send them with :meth:`Client.send_rich_message`, and stream them
    while an AI reply is generated with :meth:`Client.send_rich_message_draft`.
    The message's ``text`` keeps the plain text Telegram sends along.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        blocks (list[RichBlock]): The message's content.
        is_rtl (bool): ``True`` if the message is shown right-to-left.
    """

    def __init__(self, blocks: list[RichBlock], is_rtl: bool | None = None) -> None:
        self.blocks = blocks
        self.is_rtl = is_rtl

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any] | None) -> RichMessage | None:
        if not data:
            return None
        return cls(_parse_blocks(client, data.get("blocks") or []), is_rtl=data.get("is_rtl"))


class RichBlockParagraph(RichBlock):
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


class RichBlockSectionHeading(RichBlock):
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


class RichBlockPreformatted(RichBlock):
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


class RichBlockFooter(RichBlock):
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


class RichBlockDivider(RichBlock):
    """A divider (HTML's ``<hr/>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"divider"``.
    """

    type: ClassVar[str] = "divider"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = ()

    def __init__(self) -> None:
        pass


class RichBlockMathematicalExpression(RichBlock):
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


class RichBlockAnchor(RichBlock):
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


class RichBlockList(RichBlock):
    """A list (HTML's ``<ul>`` or ``<ol>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"list"``.
        items (list[RichBlockListItem]): The list's items.
    """

    type: ClassVar[str] = "list"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (("items", "items"),)

    def __init__(self, items: list[RichBlockListItem]) -> None:
        self.items = items


class RichBlockBlockQuotation(RichBlock):
    """A block quotation (HTML's ``<blockquote>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"blockquote"``.
        blocks (list[RichBlock]): The quoted blocks.
        credit (str | list | RichText): Who the quote is by (HTML's ``<cite>``).
            ``None`` for none.
    """

    type: ClassVar[str] = "blockquote"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("blocks", "blocks"),
        ("credit", "rt"),
    )

    def __init__(
        self,
        blocks: list[RichBlock],
        credit: str | list[Any] | RichText | None = None,
    ) -> None:
        self.blocks = blocks
        self.credit = credit


class RichBlockExpandableBlockQuotation(RichBlock):
    """A block quotation that can be expanded and collapsed again.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"expandable_blockquote"``.
        blocks (list[RichBlock]): The quoted blocks.
        credit (str | list | RichText): Who the quote is by (HTML's ``<cite>``).
            ``None`` for none.
    """

    type: ClassVar[str] = "expandable_blockquote"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("blocks", "blocks"),
        ("credit", "rt"),
    )

    def __init__(
        self,
        blocks: list[RichBlock],
        credit: str | list[Any] | RichText | None = None,
    ) -> None:
        self.blocks = blocks
        self.credit = credit


class RichBlockPullQuotation(RichBlock):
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


class RichBlockCollage(RichBlock):
    """A collage of media blocks.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"collage"``.
        blocks (list[RichBlock]): The collage's blocks.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "collage"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("blocks", "blocks"),
        ("caption", "caption"),
    )

    def __init__(self, blocks: list[RichBlock], caption: RichBlockCaption | None = None) -> None:
        self.blocks = blocks
        self.caption = caption


class RichBlockSlideshow(RichBlock):
    """A slideshow of media blocks.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"slideshow"``.
        blocks (list[RichBlock]): The slideshow's blocks.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "slideshow"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("blocks", "blocks"),
        ("caption", "caption"),
    )

    def __init__(self, blocks: list[RichBlock], caption: RichBlockCaption | None = None) -> None:
        self.blocks = blocks
        self.caption = caption


class RichBlockTable(RichBlock):
    """A table (HTML's ``<table>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"table"``.
        cells (list[list[RichBlockTableCell]]): The table's cells, row by row.
        is_bordered (bool): ``True`` if the table has borders.
        is_striped (bool): ``True`` if the table's rows are striped.
        is_compact (bool): ``True`` if the table's cells have smaller padding.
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


class RichBlockDetails(RichBlock):
    """A block that shows its content when expanded (HTML's ``<details>``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"details"``.
        summary (str | list | RichText): What the block shows while collapsed.
        blocks (list[RichBlock]): The blocks it shows when expanded.
        is_open (bool): ``True`` if the block is expanded at first.
    """

    type: ClassVar[str] = "details"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("summary", "rt"),
        ("blocks", "blocks"),
        ("is_open", "flag"),
    )

    def __init__(
        self,
        summary: str | list[Any] | RichText,
        blocks: list[RichBlock],
        is_open: bool | None = None,
    ) -> None:
        self.summary = summary
        self.blocks = blocks
        self.is_open = is_open


class RichBlockMap(RichBlock):
    """A map.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"map"``.
        location (Location): The point the map centers on.
        zoom (int): The map's zoom level.
        width (int): The map's width.
        height (int): The map's height.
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
        zoom: int,
        width: int,
        height: int,
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.location = location
        self.zoom = zoom
        self.width = width
        self.height = height
        self.caption = caption


class RichBlockButtons(RichBlock):
    """A row of buttons.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"buttons"``.
        buttons (list[RichMessageButton]): The buttons.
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


class RichBlockAnimation(RichBlock):
    """A block with an animation.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"animation"``.
        animation (Animation): The animation.
        has_spoiler (bool): ``True`` if the media is covered by a spoiler.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "animation"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("animation", "animation"),
        ("has_spoiler", "flag"),
        ("caption", "caption"),
    )

    def __init__(
        self,
        animation: Animation,
        has_spoiler: bool | None = None,
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.animation = animation
        self.has_spoiler = has_spoiler
        self.caption = caption


class RichBlockAudio(RichBlock):
    """A block with a music file.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"audio"``.
        audio (Audio): The audio.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "audio"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("audio", "audio"),
        ("caption", "caption"),
    )

    def __init__(self, audio: Audio, caption: RichBlockCaption | None = None) -> None:
        self.audio = audio
        self.caption = caption


class RichBlockDocument(RichBlock):
    """A block with a general file.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"document"``.
        document (Document): The file.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "document"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("document", "document"),
        ("caption", "caption"),
    )

    def __init__(self, document: Document, caption: RichBlockCaption | None = None) -> None:
        self.document = document
        self.caption = caption


class RichBlockPhoto(RichBlock):
    """A block with a photo.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"photo"``.
        photo (Photo): The photo.
        has_spoiler (bool): ``True`` if the media is covered by a spoiler.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "photo"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("photo", "photo"),
        ("has_spoiler", "flag"),
        ("caption", "caption"),
    )

    def __init__(
        self,
        photo: Photo,
        has_spoiler: bool | None = None,
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.photo = photo
        self.has_spoiler = has_spoiler
        self.caption = caption


class RichBlockVideo(RichBlock):
    """A block with a video.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"video"``.
        video (Video): The video.
        has_spoiler (bool): ``True`` if the media is covered by a spoiler.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "video"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("video", "video"),
        ("has_spoiler", "flag"),
        ("caption", "caption"),
    )

    def __init__(
        self,
        video: Video,
        has_spoiler: bool | None = None,
        caption: RichBlockCaption | None = None,
    ) -> None:
        self.video = video
        self.has_spoiler = has_spoiler
        self.caption = caption


class RichBlockVoiceNote(RichBlock):
    """A block with a voice note.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"voice_note"``.
        voice_note (Voice): The voice note.
        caption (RichBlockCaption): The block's caption. ``None`` for none.
    """

    type: ClassVar[str] = "voice_note"
    _fields: ClassVar[tuple[tuple[str, str], ...]] = (
        ("voice_note", "voice"),
        ("caption", "caption"),
    )

    def __init__(self, voice_note: Voice, caption: RichBlockCaption | None = None) -> None:
        self.voice_note = voice_note
        self.caption = caption


class RichBlockThinking(RichBlock):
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


_RICH_BLOCK_TYPES: dict[str, type[RichBlock]] = {
    kind.type: kind
    for kind in (
        RichBlockParagraph,
        RichBlockSectionHeading,
        RichBlockPreformatted,
        RichBlockFooter,
        RichBlockDivider,
        RichBlockMathematicalExpression,
        RichBlockAnchor,
        RichBlockList,
        RichBlockBlockQuotation,
        RichBlockExpandableBlockQuotation,
        RichBlockPullQuotation,
        RichBlockCollage,
        RichBlockSlideshow,
        RichBlockTable,
        RichBlockDetails,
        RichBlockMap,
        RichBlockButtons,
        RichBlockAnimation,
        RichBlockAudio,
        RichBlockDocument,
        RichBlockPhoto,
        RichBlockVideo,
        RichBlockVoiceNote,
        RichBlockThinking,
    )
}


def _parse_blocks(client: Client | None, data: list[Any]) -> list[RichBlock]:
    """Schema blocks as ``RichBlock*`` objects; unknown kinds are left out."""
    out = []
    for block in data:
        kind = _RICH_BLOCK_TYPES.get(block.get("type", ""))
        if kind is not None:
            out.append(kind._from_dict(client, block))
    return out


def _parse_cells(client: Client | None, data: list[Any]) -> list[list[RichBlockTableCell]]:
    return [[RichBlockTableCell._from_dict(client, cell) for cell in row] for row in data]


_PARSERS.update(
    blocks=_parse_blocks,
    items=lambda client, data: [RichBlockListItem._from_dict(client, item) for item in data],
    cells=_parse_cells,
    caption=RichBlockCaption._from_dict,
    location=lambda _client, data: Location._from_dict(data),
    photo=lambda _client, data: Photo._from_dict(data),
    animation=lambda _client, data: Animation(**data),
    audio=lambda _client, data: Audio(**data),
    document=lambda _client, data: Document(**data),
    video=lambda _client, data: Video(**data),
    voice=lambda _client, data: Voice(**data),
)
_NATIVE.update(
    cells=lambda rows, media: [[cell._to_native(media) for cell in row] for row in rows],
    caption=lambda caption, media: caption._to_native(media),
    location=lambda location, _media: {
        "latitude": location.latitude,
        "longitude": location.longitude,
    },
)

__all__ = [
    "RichBlock",
    "RichBlockAnchor",
    "RichBlockAnimation",
    "RichBlockAudio",
    "RichBlockBlockQuotation",
    "RichBlockButtons",
    "RichBlockCaption",
    "RichBlockCollage",
    "RichBlockDetails",
    "RichBlockDivider",
    "RichBlockDocument",
    "RichBlockExpandableBlockQuotation",
    "RichBlockFooter",
    "RichBlockList",
    "RichBlockListItem",
    "RichBlockMap",
    "RichBlockMathematicalExpression",
    "RichBlockParagraph",
    "RichBlockPhoto",
    "RichBlockPreformatted",
    "RichBlockPullQuotation",
    "RichBlockSectionHeading",
    "RichBlockSlideshow",
    "RichBlockTable",
    "RichBlockTableCell",
    "RichBlockThinking",
    "RichBlockVideo",
    "RichBlockVoiceNote",
    "RichMessage",
]
