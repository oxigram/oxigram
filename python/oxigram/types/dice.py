"""Dice message media."""

from __future__ import annotations

from typing import Any

from ._from_dict import FromDict


class Dice(FromDict):
    """A dice, dart, ball or other animated emoji with a random value (``Message.dice``).

    Send one with :meth:`Client.send_dice`.

    Attributes:
        emoji (str): The emoji the throw animates.
        value (int): The value the throw landed on. Its range depends on the
            emoji.
    """

    def __init__(
        self, *, emoji: str | None = None, value: int | None = None, **_extra: Any
    ) -> None:
        self.emoji = emoji
        self.value = value

    def json(self) -> dict[str, Any]:
        """This dice as a plain dict.

        Returns:
            A dict with ``emoji`` and ``value``.
        """
        return {"emoji": self.emoji, "value": self.value}

    def __repr__(self) -> str:
        return f"Dice(emoji={self.emoji!r}, value={self.value!r})"


__all__ = ["Dice"]
