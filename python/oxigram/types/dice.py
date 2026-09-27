"""Dice message media.

Pyrogram's ``Dice`` — built from the native schema dicts, the fields
Pyrogram's ``Dice._parse`` sets.
"""

from __future__ import annotations

from typing import Any


class Dice:
    """A dice with a random value from 1 to 6 for currently supported base emoji.

    Parameters:
        emoji (``str``):
            Emoji on which the dice throw animation is based.

        value (``int``):
            Value of the dice, 1-6 for currently supported base emoji.
    """

    def __init__(
        self, *, emoji: str | None = None, value: int | None = None, **_extra: Any
    ) -> None:
        self.emoji = emoji
        self.value = value

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Dice | None:
        if data is None:
            return None
        return cls(**data)

    def json(self) -> dict[str, Any]:
        return {"emoji": self.emoji, "value": self.value}

    def __repr__(self) -> str:
        return f"Dice(emoji={self.emoji!r}, value={self.value!r})"


__all__ = ["Dice"]
