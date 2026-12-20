"""Shared by the sticker set methods: an `InputSticker` as the native core
takes it."""

from __future__ import annotations

from typing import Any

from ...types import InputSticker
from ._inputs import _normalize_media_input


def _sticker_input(sticker: InputSticker) -> tuple[Any, dict[str, Any]]:
    """The sticker's file as a native media input, and its set item."""
    if not isinstance(sticker, InputSticker):
        raise TypeError(f"{type(sticker).__name__} is not an InputSticker")
    value, _ = _normalize_media_input(sticker.sticker, None, "sticker")
    return value, sticker._write()
