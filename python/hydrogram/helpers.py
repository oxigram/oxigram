"""Hydrogram's helpers, clean-room re-implemented on top of oxigram types."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TypeVar

from oxigram.types import InlineKeyboardButton, InlineKeyboardMarkup

__all__ = ["array_chunk", "ikb"]

T = TypeVar("T")


def ikb(rows: Sequence[Sequence[Sequence[Any] | str]]) -> InlineKeyboardMarkup:
    """Build an :class:`InlineKeyboardMarkup` from a compact form.

    ``rows`` is a matrix of buttons; every button is a tuple:

    * ``(text, callback_data)`` — a callback button;
    * ``(text, value, "url")`` — a URL button;
    * ``(text, value, "data")`` — an explicit callback button.
    """
    keyboard: list[list[InlineKeyboardButton]] = []
    for row in rows:
        buttons: list[InlineKeyboardButton] = []
        for item in row:
            if isinstance(item, InlineKeyboardButton):
                buttons.append(item)
                continue
            text, value, *rest = item
            kind = rest[0] if rest else "data"
            if kind == "url":
                buttons.append(InlineKeyboardButton(text=text, url=value))
            else:
                buttons.append(InlineKeyboardButton(text=text, callback_data=value))
        keyboard.append(buttons)
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def array_chunk(array: Sequence[T], size: int) -> list[list[T]]:
    """Split ``array`` into consecutive chunks of ``size`` items."""
    if size <= 0:
        raise ValueError("size must be positive")
    return [list(array[i : i + size]) for i in range(0, len(array), size)]
