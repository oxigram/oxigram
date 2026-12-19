"""Hydrogram's keyboard helpers, clean-room re-implemented on top of oxigram
types from their documented behavior."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, TypeVar

from oxigram.types import (
    ForceReply,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

__all__ = ["array_chunk", "bki", "btn", "force_reply", "ikb", "kb", "kbtn", "ntb"]

T = TypeVar("T")

# The action fields of an inline button, in the order `ntb` looks for them.
_BUTTON_KINDS = (
    "callback_data",
    "url",
    "switch_inline_query",
    "switch_inline_query_current_chat",
    "callback_game",
)


def btn(text: str, value: Any, type: str = "callback_data") -> InlineKeyboardButton:
    """An inline button whose ``type`` field (``callback_data``, ``url``,
    ``switch_inline_query``, …) is ``value``."""
    return InlineKeyboardButton(text, **{type: value})


def ikb(rows: Sequence[Sequence[Any]]) -> InlineKeyboardMarkup:
    """An inline keyboard from rows of buttons, each a ``(text, value)`` or
    ``(text, value, type)`` tuple (see :func:`btn`), a plain string used as
    both text and callback data, or a ready :class:`InlineKeyboardButton`."""

    def button(item: Any) -> InlineKeyboardButton:
        if isinstance(item, InlineKeyboardButton):
            return item
        if isinstance(item, str):
            return btn(item, item)
        return btn(*item)

    return InlineKeyboardMarkup([[button(item) for item in row] for row in rows])


def ntb(button: InlineKeyboardButton) -> list[Any]:
    """An inline button as the ``[text, value]`` / ``[text, value, type]``
    list :func:`ikb` takes (the type is omitted for callback buttons)."""
    for kind in _BUTTON_KINDS:
        value = getattr(button, kind)
        if value is not None:
            return [button.text, value] if kind == "callback_data" else [button.text, value, kind]
    raise ValueError(f"inline button {button.text!r} has no action to convert")


def bki(keyboard: InlineKeyboardMarkup) -> list[list[list[Any]]]:
    """An inline keyboard back to :func:`ikb`'s rows of lists."""
    return [[ntb(button) for button in row] for row in keyboard.inline_keyboard]


kbtn = KeyboardButton


def kb(rows: Sequence[Sequence[Any]], **kwargs: Any) -> ReplyKeyboardMarkup:
    """A reply keyboard from rows of buttons, each a string, a dict of
    :class:`KeyboardButton` arguments or a ready button; ``kwargs`` go to
    :class:`ReplyKeyboardMarkup` (``resize_keyboard``, …)."""

    def button(item: Any) -> KeyboardButton:
        if isinstance(item, str):
            return KeyboardButton(item)
        if isinstance(item, dict):
            return KeyboardButton(**item)
        return item

    return ReplyKeyboardMarkup([[button(item) for item in row] for row in rows], **kwargs)


def force_reply(selective: bool = True) -> ForceReply:
    """A :class:`ForceReply` markup."""
    return ForceReply(selective=selective)


def array_chunk(array: Sequence[T], size: int) -> list[list[T]]:
    """Split ``array`` into consecutive chunks of ``size`` items."""
    if size <= 0:
        raise ValueError("size must be positive")
    return [list(array[i : i + size]) for i in range(0, len(array), size)]
