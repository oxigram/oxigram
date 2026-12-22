"""``Object``, the base of the types, and ``List``: printed the way
Pyrogram prints them (a JSON dump naming each object's type)."""

from __future__ import annotations

import copy
import json
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING, Any, ClassVar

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
    attributes = _attributes(value) if isinstance(value, Object) else vars(value)
    for key, item in attributes.items():
        if not key.startswith("_") and item is not None:
            out[key] = "*" * 9 if key == "phone_number" else pyrogram_dump(item)
    return out


def _stored(obj: Object) -> dict[str, Any]:
    """The attributes ``obj`` itself holds: without those a `SparseObject`
    leaves to its class, and without filling them in as ``vars()`` does."""
    return _INSTANCE_DICT.__get__(obj)


def _attributes(obj: Object) -> dict[str, Any]:
    """Every attribute of ``obj``, in the order its type declares them."""
    if isinstance(obj, SparseObject):
        return {**obj._defaults, **_stored(obj)}
    return vars(obj)


def _public(obj: Object) -> dict[str, Any]:
    return {key: value for key, value in _attributes(obj).items() if not key.startswith("_")}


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
        for value in list(_stored(self).values()):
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
        state = dict(_stored(self))
        state.pop("_client", None)
        return state

    def __setstate__(self, state: dict[str, Any]) -> None:
        _stored(self).update(state)
        self._client = None

    def __copy__(self) -> Object:
        new = type(self).__new__(type(self))
        _stored(new).update(_stored(self))
        return new

    def __deepcopy__(self, memo: dict[int, Any]) -> Object:
        # A copy shares the client (it isn't copied) and stays bound to it.
        new = type(self).__new__(type(self))
        memo[id(self)] = new
        _stored(new).update(copy.deepcopy(self.__getstate__(), memo))
        _stored(new)["_client"] = _stored(self).get("_client")
        return new

    def __str__(self) -> str:
        return json.dumps(pyrogram_dump(self), indent=4, ensure_ascii=False)

    def __repr__(self) -> str:
        fields = ", ".join(
            f"{key}={value!r}"
            for key, value in _attributes(self).items()
            if not key.startswith("_") and value is not None
        )
        return f"pyrogram.types.{type(self).__name__}({fields})"


# The descriptor behind `__dict__`, which `SparseObject` puts a property over.
_INSTANCE_DICT: Any = Object.__dict__["__dict__"]


class SparseObject(Object):
    """An object that keeps only the attributes that hold something.

    A message has about 150 attributes and most are ``None``: storing them all
    took more memory than the rest of the message, times the thousands the
    client's cache holds. Here the class has the ``None`` (see
    `_declare_defaults`) and `_drop_defaults` takes it out of the object.

    ``vars(obj)`` and ``obj.__dict__`` still have every attribute, as in
    Pyrogram: reading them fills in the object's missing ones for good.
    Library code uses `_attributes` or `_stored`, which don't.
    """

    # Attribute name -> what it is when not stored, in declaration order.
    _defaults: ClassVar[dict[str, Any]] = {}

    @classmethod
    def _declare_defaults(cls, defaults: dict[str, Any]) -> None:
        """Give the class the attributes its objects may leave out."""
        for name, value in defaults.items():
            setattr(cls, name, value)
        cls._defaults = defaults

    @classmethod
    def _declare_parameters(cls) -> None:
        """`_declare_defaults` for a type whose attributes are its
        constructor's parameters, ``None`` when not given."""
        code = cls.__init__.__code__
        names = code.co_varnames[1 : code.co_argcount + code.co_kwonlyargcount]
        cls._declare_defaults(
            {**dict.fromkeys(name for name in names if name != "client"), "_client": None}
        )

    def _drop_defaults(self) -> None:
        """Stop storing the attributes that are at their default."""
        defaults = self._defaults
        # A new dict: one that has grown keeps its size when emptied.
        _INSTANCE_DICT.__set__(
            self,
            {
                name: value
                for name, value in _stored(self).items()
                if name not in defaults or value is not defaults[name]
            },
        )

    @property
    def __dict__(self) -> dict[str, Any]:  # type: ignore[override]
        stored = _stored(self)
        if not self._defaults.keys() <= stored.keys():
            stored = {**self._defaults, **stored}
            _INSTANCE_DICT.__set__(self, stored)
        return stored

    @__dict__.setter
    def __dict__(self, value: dict[str, Any]) -> None:
        _INSTANCE_DICT.__set__(self, value)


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
