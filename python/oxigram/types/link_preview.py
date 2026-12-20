"""Link previews past Pyrogram 2.0.106: `LinkPreviewOptions`."""

from __future__ import annotations

from typing import Any

from .object import Object


class LinkPreviewOptions(Object):
    """How a text message's link preview is built.

    Pass one as the ``link_preview_options`` of :meth:`Client.send_message`
    and the text edits; received messages carry theirs in
    ``Message.link_preview_options``. New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        is_disabled (bool): Send no link preview.
        url (str): The URL to preview, instead of the first one in the text.
        prefer_small_media (bool): Shrink the preview's media, if it can be.
            Without ``url``, applies to the text's first link.
        prefer_large_media (bool): Enlarge the preview's media, if it can be.
            Without ``url``, applies to the text's first link.
        show_above_text (bool): Show the preview above the text instead of
            below it.

    Example:
        ```python
        from oxigram.types import LinkPreviewOptions

        await app.send_message(
            chat_id,
            "Read https://example.com",
            link_preview_options=LinkPreviewOptions(show_above_text=True),
        )
        ```
    """

    def __init__(
        self,
        *,
        is_disabled: bool | None = None,
        url: str | None = None,
        prefer_small_media: bool | None = None,
        prefer_large_media: bool | None = None,
        show_above_text: bool | None = None,
    ) -> None:
        self.is_disabled = is_disabled
        self.url = url
        self.prefer_small_media = prefer_small_media
        self.prefer_large_media = prefer_large_media
        self.show_above_text = show_above_text

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> LinkPreviewOptions | None:
        if not data:
            return None
        return cls(
            is_disabled=data.get("is_disabled"),
            url=data.get("url"),
            prefer_small_media=data.get("prefer_small_media"),
            prefer_large_media=data.get("prefer_large_media"),
            show_above_text=data.get("show_above_text"),
        )
