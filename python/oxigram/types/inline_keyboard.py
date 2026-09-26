from __future__ import annotations

import json
from collections.abc import Sequence
from typing import Any


class InlineKeyboardButton:
    """One button of an inline keyboard (callback_data, url, …)."""

    def __init__(
        self,
        text: str | None = None,
        callback_data: str | None = None,
        url: str | None = None,
        **_extra: Any,
    ) -> None:
        self.text = text
        self.callback_data = callback_data
        self.url = url
        self.__dict__.update(_extra)

    def _to_dict(self) -> dict[str, str]:
        button: dict[str, str] = {"text": self.text or ""}
        if self.callback_data is not None:
            button["callback_data"] = str(self.callback_data)
        if self.url is not None:
            button["url"] = str(self.url)
        return button

    def __repr__(self) -> str:
        return f"InlineKeyboardButton(text={self.text!r})"


class InlineKeyboardMarkup:
    """An inline keyboard attached to a message.

    Rows accept both :class:`InlineKeyboardButton` instances and the compact
    tuple form ``(text, callback_data | url, "url"?)`` that ``ikb``-style
    helpers produce.
    """

    def __init__(
        self,
        inline_keyboard: Sequence[Sequence[InlineKeyboardButton | tuple | list]] | None = None,
    ):
        self.inline_keyboard = [list(row) for row in (inline_keyboard or [])]

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> InlineKeyboardMarkup | None:
        if data is None:
            return None
        return cls(
            inline_keyboard=[
                [InlineKeyboardButton(**button) for button in row]
                for row in data.get("inline_keyboard", [])
            ]
        )

    def _to_native_json(self) -> str:
        """The serialized form the native core understands."""
        rows: list[list[dict[str, str]]] = []
        for row in self.inline_keyboard:
            buttons: list[dict[str, str]] = []
            for button in row:
                native: dict[str, str] | None = None
                if isinstance(button, InlineKeyboardButton):
                    native = button._to_dict()
                elif isinstance(button, (tuple, list)):
                    text, value, *rest = button
                    kind = rest[0] if rest else "callback_data"
                    if kind == "url":
                        native = {"text": str(text), "url": str(value)}
                    else:
                        native = {"text": str(text), "callback_data": str(value)}
                if native is None:
                    raise TypeError(f"cannot serialize button {button!r}")
                buttons.append(native)
            rows.append(buttons)
        return json.dumps(rows)

    def __repr__(self) -> str:
        return f"InlineKeyboardMarkup(rows={len(self.inline_keyboard)})"
