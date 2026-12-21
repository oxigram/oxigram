"""Raw TL types and functions — the ``pyrogram.raw`` escape hatch.

The classes are generated lazily from the schema bundled with the native
core (grammers' ``tl/api.tl``; ``raw.all.layer`` reports the layer): every
constructor with its id, namespace and parameters, plus a byte-exact TL
serializer and deserializer. Requests go through ``Client.invoke`` — the one
raw wire channel the core exposes — so anything the typed surface does not
cover is reachable:

    from pyrogram.raw import functions, types
    await app.invoke(functions.Ping(ping_id=0))

Behavior notes:

* ``write()`` returns the full request body — constructor id first, the
  flags word computed from whichever optional parameters are set.
* ``read_object`` parses a response body (constructor id first) into the
  matching class; a constructor this schema does not know (a newer server
  layer) yields a :class:`TLUnknown` placeholder instead of raising.
"""

from __future__ import annotations

import io
import json
import struct
from typing import Any, ClassVar

from .. import bridge

__all__ = ["TLObject", "TLUnknown", "layer", "read_object"]

# ---------------------------------------------------------------------------
# The schema index (built once, on first use)

_NAMESPACES: dict[tuple[str, tuple[str, ...]], dict[str, dict[str, Any]]] | None = None
_INDEX: dict[str, Any] | None = None


def _index() -> dict[str, Any]:
    global _INDEX
    if _INDEX is None:
        document = json.loads(bridge.load_native().tl_schema())
        by_id: dict[int, dict[str, Any]] = {}
        by_full: dict[str, dict[str, Any]] = {}
        by_type: dict[str, list[dict[str, Any]]] = {}
        for constructor in document["constructors"]:
            for param in constructor["params"]:
                # TL's `self` flag (user.self) would shadow the method
                # receiver; Pyrogram names it `is_self`.
                if param["name"] == "self":
                    param["name"] = "is_self"
            by_id[constructor["id"]] = constructor
            by_full[constructor["full"]] = constructor
            by_type.setdefault(constructor["ty"], []).append(constructor)
        _INDEX = {
            "layer": document["layer"],
            "by_id": by_id,
            "by_full": by_full,
            "by_type": by_type,
        }
    return _INDEX


def _namespaces() -> dict[tuple[str, tuple[str, ...]], dict[str, dict[str, Any]]]:
    """Definitions grouped by ``(category, namespace)``, keyed by class name."""
    global _NAMESPACES
    if _NAMESPACES is None:
        grouped: dict[tuple[str, tuple[str, ...]], dict[str, dict[str, Any]]] = {}
        for definition in _index()["by_full"].values():
            key = (definition["cat"], tuple(definition["ns"]))
            grouped.setdefault(key, {})[_pascal(definition["name"])] = definition
        _NAMESPACES = grouped
    return _NAMESPACES


def namespaces(category: str) -> list[tuple[str, ...]]:
    """Every non-root namespace of a category ("types" or "functions")."""
    return sorted(ns for cat, ns in _namespaces() if cat == category and ns)


def class_names(category: str, namespace: tuple[str, ...]) -> list[str]:
    return sorted(_namespaces().get((category, namespace), {}))


def find_class(category: str, namespace: tuple[str, ...], name: str) -> type[TLObject] | None:
    """The class ``name`` under one namespace, built on first request."""
    definition = _namespaces().get((category, namespace), {}).get(name)
    return None if definition is None else _class_for(definition)


def type_of(obj: Any) -> str | None:
    """The TL type of a raw object (``User`` for a ``user``), or the return
    type of a raw function (``Vector<User>`` for ``users.getUsers``);
    ``None`` for anything else."""
    definition = _index()["by_id"].get(getattr(obj, "ID", None))
    return None if definition is None else definition["ty"]


def layer() -> int:
    """The MTProto layer of the bundled schema."""
    return int(_index()["layer"])


def _definition_for_type(ty: str) -> dict[str, Any] | None:
    """The one constructor of a *bare* type (bare types have exactly one);
    `None` when this schema does not know the type."""
    return _index()["by_type"].get(ty, [None])[0]


# ---------------------------------------------------------------------------
# TL primitives (little-endian, length-prefixed payloads 4-byte aligned)

_VECTOR_ID = 0x1CB5C415
_BOOL_TRUE = 0x997275B5
_BOOL_FALSE = 0xBC799737


def _pad(length: int) -> int:
    return -(length + 1) % 4


def _write_string(buf: io.BytesIO, value: str) -> None:
    _write_bytes(buf, value.encode("utf-8"))


def _write_bytes(buf: io.BytesIO, value: bytes) -> None:
    length = len(value)
    if length <= 253:
        buf.write(bytes([length]))
        buf.write(value)
        buf.write(b"\x00" * _pad(length))
    else:
        buf.write(b"\xfe")
        buf.write(struct.pack("<i", length)[:3])
        buf.write(value)
        buf.write(b"\x00" * (-length % 4))


def _read_bytes(buf: io.BytesIO) -> bytes:
    first = buf.read(1)[0]
    if first <= 253:
        length = first
        padding = _pad(length)
    else:
        length = int.from_bytes(buf.read(3), "little")
        padding = -length % 4 if length % 4 else 0
    value = buf.read(length)
    if padding:
        buf.read(padding)
    return value


def _read_int(buf: io.BytesIO, size: int = 4) -> int:
    return int.from_bytes(buf.read(size), "little", signed=True)


# ---------------------------------------------------------------------------
# The base object


class TLObject:
    """A raw TL constructor instance (generated per schema entry)."""

    ID: int = 0
    QUALNAME: str = ""
    PARAMS: ClassVar[list[dict[str, Any]]] = []

    def __init__(self, **kwargs: Any) -> None:
        for param in self.PARAMS:
            setattr(self, param["name"], None)
        for key, value in kwargs.items():
            if not hasattr(self, key):
                raise TypeError(f"{type(self).__name__} has no parameter {key!r}")
            setattr(self, key, value)
        missing = [
            param["name"]
            for param in self.PARAMS
            if _is_required(param) and param["name"] not in kwargs
        ]
        if missing:
            raise TypeError(
                f"{type(self).__name__}() missing required parameter(s): {', '.join(missing)}"
            )

    def write(self, boxed: bool = True) -> bytes:
        """Serialize: the constructor id (unless the context is bare) then
        the parameters, the flags word computed from the optional ones
        that are set."""
        buf = io.BytesIO()
        if boxed:
            buf.write(struct.pack("<I", self.ID))
        self._write_params(buf)
        return buf.getvalue()

    def _write_params(self, buf: io.BytesIO) -> None:
        # A `true` parameter exists only as its flag bit, so it is set by
        # truthiness: `silent=False` must leave the bit clear.
        flags_bits: dict[str, int] = {}
        for param in self.PARAMS:
            flag = param["flag"]
            if flag is None:
                continue
            value = getattr(self, param["name"])
            is_set = bool(value) if param["ty"] == "true" else value is not None
            if is_set:
                flags_bits[flag[0]] = flags_bits.get(flag[0], 0) | (1 << flag[1])

        for param in self.PARAMS:
            name = param["name"]
            ty = param["ty"]
            flag = param["flag"]
            value = getattr(self, name)

            if ty == "#":
                buf.write(struct.pack("<I", flags_bits.get(name, 0)))
            elif value is None:
                if flag is None:
                    raise TypeError(f"{type(self).__name__}.{name} is required but is None")
            elif ty == "true":
                pass  # the flag bit alone carries the value
            elif ty.startswith("vector<") or ty.startswith("Vector<"):
                _write_vector(buf, ty, value, ty[7:-1])
            elif ty == "!X":
                _write_object(buf, "object", value)
            else:
                _write_object(buf, ty, value)

    def to_dict(self) -> dict[str, Any]:
        return {param["name"]: getattr(self, param["name"]) for param in self.PARAMS}

    def __repr__(self) -> str:
        parts = ", ".join(
            f"{param['name']}={getattr(self, param['name'])!r}"
            for param in self.PARAMS
            if getattr(self, param["name"], None) is not None
        )
        return f"{type(self).__name__}({parts})"

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, TLObject)
            and type(self) is type(other)
            and self.to_dict() == other.to_dict()
        )


def _is_required(param: dict[str, Any]) -> bool:
    # flags words are computed at write time, never passed in
    return param["flag"] is None and param["ty"] != "#"


def _write_vector(buf: io.BytesIO, ty: str, value: Any, inner: str) -> None:
    items = list(value)
    if not ty.startswith("v"):  # boxed vectors carry the constructor id
        buf.write(struct.pack("<I", _VECTOR_ID))
    buf.write(struct.pack("<i", len(items)))
    for item in items:
        if item is None:
            raise TypeError("cannot serialize None inside a vector")
        if isinstance(item, TLObject):
            _write_object(buf, inner, item)
        else:
            _write_scalar(buf, inner, item)


def _write_object(buf: io.BytesIO, ty: str, value: Any) -> None:
    if not isinstance(value, TLObject):
        _write_scalar(buf, ty, value)
        return
    # Boxed (capitalized) types carry their constructor id; bare ones are
    # their one possible layout, so the id is omitted.
    last = ty.split(".")[-1] if ty else ""
    boxed = not (last and last[:1].islower())
    buf.write(value.write(boxed=boxed))


def _write_scalar(buf: io.BytesIO, ty: str, value: Any) -> None:
    if ty == "string":
        _write_string(buf, str(value))
    elif ty == "bytes":
        _write_bytes(buf, bytes(value))
    elif ty in ("int", "#"):
        buf.write(struct.pack("<i", int(value)))
    elif ty == "long":
        buf.write(struct.pack("<q", int(value)))
    elif ty == "int128":
        buf.write(int(value).to_bytes(16, "little", signed=True))
    elif ty == "int256":
        buf.write(int(value).to_bytes(32, "little", signed=True))
    elif ty == "double":
        buf.write(struct.pack("<d", float(value)))
    elif ty in ("Bool", "bool"):
        buf.write(struct.pack("<I", _BOOL_TRUE if value else _BOOL_FALSE))
    else:
        raise TypeError(f"cannot serialize {value!r} as {ty}")


# ---------------------------------------------------------------------------
# Deserialization


class TLUnknown(TLObject):
    """A constructor this schema does not know (a newer server layer):
    carries the id and the raw bytes instead of parsed parameters."""

    def __init__(self, constructor_id: int, body: bytes) -> None:
        self.ID = constructor_id
        self._bytes = body

    def write(self, boxed: bool = True) -> bytes:
        return (struct.pack("<I", self.ID) + self._bytes) if boxed else self._bytes

    def __repr__(self) -> str:
        return f"TLUnknown(id=0x{self.ID:08x}, {len(self._bytes)} bytes)"


def read_object(constructor_id: int, body: bytes, ty: str | None = None) -> Any:
    """Parse a response body (everything after its constructor id).

    A vector comes back as a list. Its items are read as ``ty`` says (the
    function's return type, such as ``Vector<User>``); without it they are
    inferred as Pyrogram does: 4-byte items are ints, 8-byte ones longs,
    anything else boxed objects.
    """
    if constructor_id == _VECTOR_ID:
        buf = io.BytesIO(body)
        if ty is not None and ty[:7] in ("Vector<", "vector<"):
            return _read_vector(buf, ty[7:-1])
        count = _read_int(buf)
        if count <= 0:
            return []
        size = (len(body) - 4) / count
        inner = "int" if size == 4 else "long" if size == 8 else "Object"
        return [_read_object_value(buf, inner) for _ in range(count)]
    definition = _index()["by_id"].get(constructor_id)
    if definition is None:
        return TLUnknown(constructor_id, body)
    cls = _class_for(definition)
    kwargs = _parse_params(definition, io.BytesIO(body))
    return cls(**kwargs)


def _parse_params(definition: dict[str, Any], buf: io.BytesIO) -> dict[str, Any]:
    """Read a definition's parameters from a stream (shared by the boxed and
    bare paths — a bare object is its parameters with no id prefix)."""
    kwargs: dict[str, Any] = {}
    flags_bits: dict[str, int] = {}

    for param in definition["params"]:
        name = param["name"]
        ty = param["ty"]
        flag = param["flag"]

        if flag is not None:
            bits = flags_bits.get(flag[0])
            if bits is None or not bits >> flag[1] & 1:
                kwargs[name] = None
                continue

        if ty == "#":
            bits = struct.unpack("<I", buf.read(4))[0]
            flags_bits[name] = bits
            kwargs[name] = bits
        elif ty == "int":
            kwargs[name] = _read_int(buf)
        elif ty == "long":
            kwargs[name] = _read_int(buf, 8)
        elif ty == "int128":
            kwargs[name] = int.from_bytes(buf.read(16), "little", signed=True)
        elif ty == "int256":
            kwargs[name] = int.from_bytes(buf.read(32), "little", signed=True)
        elif ty == "double":
            kwargs[name] = struct.unpack("<d", buf.read(8))[0]
        elif ty == "string":
            kwargs[name] = _read_bytes(buf).decode("utf-8", errors="replace")
        elif ty == "bytes":
            kwargs[name] = _read_bytes(buf)
        elif ty in ("Bool", "bool"):
            kwargs[name] = struct.unpack("<I", buf.read(4))[0] == _BOOL_TRUE
        elif ty == "true":
            kwargs[name] = True
        elif ty.startswith("vector<") or ty.startswith("Vector<"):
            if ty[0] == "V":
                buf.read(4)  # the vector constructor id
            kwargs[name] = _read_vector(buf, ty[7:-1])
        else:
            kwargs[name] = _read_object_value(buf, ty)

    return kwargs


def _read_vector(buf: io.BytesIO, inner: str) -> list[Any]:
    """A vector's count then its items (the caller consumes any boxed id)."""
    count = _read_int(buf)
    return [_read_object_value(buf, inner) for _ in range(max(count, 0))]


def _read_object_value(buf: io.BytesIO, ty: str) -> Any:
    """One value of an object-typed slot: boxed types read the constructor
    id and dispatch; bare types read their single layout inline."""
    if ty in ("string", "bytes", "int", "long", "int128", "int256", "double", "Bool", "bool"):
        return _read_scalar(buf, ty)

    last = ty.split(".")[-1]
    if last[:1].islower():
        definition = _definition_for_type(ty)
        if definition is None:
            raise ValueError(f"unknown bare type {ty!r}")
        cls = _class_for(definition)
        kwargs = _parse_params(definition, buf)
        return cls(**kwargs)

    constructor_id = struct.unpack("<I", buf.read(4))[0]
    definition = _index()["by_id"].get(constructor_id)
    if definition is None:
        # Without the schema the object's size is unknowable, so the
        # placeholder takes the rest of the buffer.
        return TLUnknown(constructor_id, buf.read())
    cls = _class_for(definition)
    kwargs = _parse_params(definition, buf)
    return cls(**kwargs)


def _read_scalar(buf: io.BytesIO, ty: str) -> Any:
    if ty == "string":
        return _read_bytes(buf).decode("utf-8", errors="replace")
    if ty == "bytes":
        return _read_bytes(buf)
    if ty == "int":
        return _read_int(buf)
    if ty == "long":
        return _read_int(buf, 8)
    if ty == "int128":
        return int.from_bytes(buf.read(16), "little", signed=True)
    if ty == "int256":
        return int.from_bytes(buf.read(32), "little", signed=True)
    if ty == "double":
        return struct.unpack("<d", buf.read(8))[0]
    if ty in ("Bool", "bool"):
        return struct.unpack("<I", buf.read(4))[0] == _BOOL_TRUE
    raise ValueError(ty)


# ---------------------------------------------------------------------------
# The dynamic classes

_CLASS_CACHE: dict[str, type[TLObject]] = {}


def _pascal(name: str) -> str:
    return name[:1].upper() + name[1:]


def _class_for(definition: dict[str, Any]) -> type[TLObject]:
    full = definition["full"]
    cls = _CLASS_CACHE.get(full)
    if cls is not None:
        return cls

    name = _pascal(definition["name"])
    module_path = ".".join([definition["cat"], *definition["ns"]])

    cls = type(
        name,
        (TLObject,),
        {
            "ID": definition["id"],
            "QUALNAME": f"{module_path}.{name}",
            "PARAMS": definition["params"],
            "__module__": f"oxigram.raw.{module_path}",
            "__qualname__": name,
        },
    )
    _CLASS_CACHE[full] = cls
    return cls
