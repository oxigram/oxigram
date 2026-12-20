"""HTML widgets, past Pyrogram 2.0.106: widget messages and the queries
their widgets send to the bot."""

from __future__ import annotations

from typing import Any

from .object import Object


class Widget(Object):
    """An HTML widget a bot sent in a message (``Message.widget``).

    Bots send one with :meth:`Client.send_widget`, or send a shared one
    again with :meth:`Client.send_shared_widget`. New in oxigram, past
    Pyrogram 2.0.106.

    Attributes:
        id (str): The id of the shared widget, to send it again with
            :meth:`Client.send_shared_widget`. ``None`` when the widget
            isn't shared.
        width (int): The widget's width, in logical pixels. ``None`` when it
            takes the whole width of the message bubble.
        height (int): The widget's height, in logical pixels. ``None`` when
            its height isn't fixed.
        html (str): The widget's HTML code.
        public_data (str): The data the widget shows wherever it is shown;
            every message with a shared widget has the same. ``None`` when
            there is none.
        chat_data (str): The data of the widget in this message. ``None``
            when there is none.
    """

    def __init__(
        self,
        *,
        id: str | None = None,
        width: int | None = None,
        height: int | None = None,
        html: str = "",
        public_data: str | None = None,
        chat_data: str | None = None,
    ) -> None:
        self.id = id
        self.width = width
        self.height = height
        self.html = html
        self.public_data = public_data
        self.chat_data = chat_data

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Widget | None:
        if not data:
            return None
        return cls(
            id=data.get("id"),
            width=data.get("width"),
            height=data.get("height"),
            html=data.get("html") or "",
            public_data=data.get("public_data"),
            chat_data=data.get("chat_data"),
        )
