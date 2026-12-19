"""``Object``, the base of the types, and ``List``: printed the way
Pyrogram prints them (a JSON dump naming each object's type)."""

from __future__ import annotations

import json
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..client import Client


def pyrogram_dump(value: Any) -> Any:
    """``value`` the way Pyrogram prints its objects: a ``"_"`` key naming the
    type, then every public attribute that is not None; datetimes and enums as
    strings, bytes as their repr."""
    if isinstance(value, Enum):
        return f"enums.{value!r}"
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, datetime):
        return str(value)
    if isinstance(value, bytes):
        return repr(value)
    if isinstance(value, (list, tuple)):
        return [pyrogram_dump(item) for item in value]
    if isinstance(value, dict):
        return {key: pyrogram_dump(item) for key, item in value.items()}
    out: dict[str, Any] = {"_": type(value).__name__}
    for key, item in vars(value).items():
        if not key.startswith("_") and item is not None:
            out[key] = pyrogram_dump(item)
    return out


class Object:
    """The base of every type: prints as Pyrogram's JSON dump."""

    _client: Client | None

    def bind(self, client: Client) -> None:
        """Bind ``client`` to this object and every object nested in it, so
        their bound methods work (for objects built by hand or unpickled)."""
        self._client = client
        for value in vars(self).values():
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, Object):
                    item.bind(client)

    def __str__(self) -> str:
        return json.dumps(pyrogram_dump(self), indent=4, ensure_ascii=False)

    def __repr__(self) -> str:
        fields = ", ".join(
            f"{key}={value!r}"
            for key, value in vars(self).items()
            if not key.startswith("_") and value is not None
        )
        return f"pyrogram.types.{type(self).__name__}({fields})"


class List(list):
    """A list of objects that prints like one."""

    __slots__ = ()

    def __str__(self) -> str:
        return json.dumps(pyrogram_dump(list(self)), indent=4, ensure_ascii=False)

    def __repr__(self) -> str:
        return f"pyrogram.types.List([{','.join(repr(item) for item in self)}])"
