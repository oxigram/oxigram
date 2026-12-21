"""``Object``, the base of the types, and ``List``: printed the way
Pyrogram prints them (a JSON dump naming each object's type)."""

from __future__ import annotations

import copy
import json
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..client import Client


def pyrogram_dump(value: Any) -> Any:
    """``value`` the way Pyrogram prints its objects: a ``"_"`` key naming the
    type, then every public attribute that is not None; datetimes and enums as
    strings, bytes as their repr. Values that aren't objects of this library,
    such as the ``re.Match`` objects ``filters.regex`` stores in ``matches``,
    are written as their repr. A ``phone_number`` attribute is masked as
    ``"*********"``, so printed objects don't leak phone numbers."""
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
    if not isinstance(value, Object):
        from ..raw.core import TLObject

        if not isinstance(value, TLObject):
            return repr(value)
    out: dict[str, Any] = {"_": type(value).__name__}
    for key, item in vars(value).items():
        if not key.startswith("_") and item is not None:
            out[key] = "*" * 9 if key == "phone_number" else pyrogram_dump(item)
    return out


def _public(obj: Object) -> dict[str, Any]:
    return {key: value for key, value in vars(obj).items() if not key.startswith("_")}


class Object:
    """The base of every oxigram type.

    ``str(obj)`` gives the object as indented JSON, the way Pyrogram prints
    its objects: a ``"_"`` key naming the type, then every public attribute
    that isn't ``None``, with dates and enums written as strings and phone
    numbers masked.
    ``repr(obj)`` lists the same attributes as a constructor call. Two objects
    are equal when their public attributes are.

    Example:
        ```python
        message = await app.send_message("me", "Hi")
        print(message)
        ```
    """

    _client: Client | None

    def bind(self, client: Client) -> None:
        """Bind a client to this object and every object nested in it.

        Objects that come from a client are already bound to it. Bind the ones
        built by hand or unpickled so their bound methods (such as
        ``Message.reply_text`` or ``Chat.get_member``) have a client to use.

        Args:
            client: The client the bound methods should use.

        Example:
            ```python
            import pickle

            message = pickle.loads(data)
            message.bind(app)
            await message.reply_text("Restored")
            ```
        """
        self._client = client
        for value in vars(self).values():
            for item in value if isinstance(value, list) else [value]:
                if isinstance(item, Object):
                    item.bind(client)

    def __eq__(self, other: object) -> bool:
        # Objects are equal when their public attributes are, as in Pyrogram
        # (where they are unhashable too, unless a type defines its own hash:
        # defining __eq__ here leaves __hash__ None).
        if not isinstance(other, Object):
            return NotImplemented
        return _public(self) == _public(other)

    def __getstate__(self) -> dict[str, Any]:
        # The client stays behind: it can't be pickled. Unpickled objects are
        # bound again with `bind`.
        state = dict(vars(self))
        state.pop("_client", None)
        return state

    def __setstate__(self, state: dict[str, Any]) -> None:
        self.__dict__.update(state)
        self._client = None

    def __copy__(self) -> Object:
        new = type(self).__new__(type(self))
        new.__dict__.update(vars(self))
        return new

    def __deepcopy__(self, memo: dict[int, Any]) -> Object:
        # A copy shares the client (it isn't copied) and stays bound to it.
        new = type(self).__new__(type(self))
        memo[id(self)] = new
        new.__dict__.update(copy.deepcopy(self.__getstate__(), memo))
        new.__dict__["_client"] = vars(self).get("_client")
        return new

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
    """A list of oxigram objects that prints like one.

    Methods that return several objects return them in a ``List``: it is a
    plain ``list``, and ``str()`` gives the whole list as indented JSON, in
    the same format as :class:`Object`.
    """

    __slots__ = ()

    def __str__(self) -> str:
        return json.dumps(pyrogram_dump(list(self)), indent=4, ensure_ascii=False)

    def __repr__(self) -> str:
        return f"pyrogram.types.List([{','.join(repr(item) for item in self)}])"
