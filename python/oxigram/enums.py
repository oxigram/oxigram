"""Pyrogram-compatible enumerations (same names and string values)."""

from __future__ import annotations

from enum import Enum, auto


class AutoName(str, Enum):
    """String enum whose value is the lowercased member name, like Pyrogram's."""

    @staticmethod
    def _generate_next_value_(name, start, count, last_values):
        return name.lower()

    def __repr__(self):
        return f"{type(self).__name__}.{self.name}"


class ParseMode(AutoName):
    """Parse modes for text messages.

    ``DEFAULT`` and ``MARKDOWN`` both map to grammers' markdown builder;
    ``HTML`` maps to grammers' HTML builder; ``DISABLED`` sends plain text.
    """

    DEFAULT = auto()
    MARKDOWN = auto()
    HTML = auto()
    DISABLED = auto()


class ChatType(AutoName):
    PRIVATE = auto()
    BOT = auto()
    GROUP = auto()
    SUPERGROUP = auto()
    CHANNEL = auto()


__all__ = ["AutoName", "ChatType", "ParseMode"]
