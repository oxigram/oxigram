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

_INDEX: dict[str, Any] | None = None


def _index() -> dict[str, Any]:
    global _INDEX
    if _INDEX is None:
        document = json.loads(bridge.load_native().tl_schema())
        by_id: dict[int, dict[str, Any]] = {}
        by_full: dict[str, dict[str, Any]] = {}
        by_type: dict[str, list[dict[str, Any]]] = {}
        for constructor in document["constructors"]:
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

    CONSTRUCTOR_ID: int = 0
    QUALNAME: str = ""
    PARAMS: ClassVar[list[dict[str, Any]]] = []

    def __init__(self, **kwargs: Any) -> None:
        for param in self.PARAMS:
            setattr(self, param["name"], None)
        for key, value in kwargs.items():
            if not hasattr(self, key):
                raise TypeError(f"{type(self).__name__} has no parameter {key!r}")
            setattr(self, key, value)

    # -- serialization -----------------------------------------------------

    def write(self, boxed: bool = True) -> bytes:
        """Serialize: the constructor id (unless the context is bare) then
        the parameters, the flags word computed from the optional ones
        that are set."""
        buf = io.BytesIO()
        if boxed:
            buf.write(struct.pack("<I", self.CONSTRUCTOR_ID))
        self._write_params(buf)
        return buf.getvalue()

    def _write_params(self, buf: io.BytesIO) -> None:
        # The bits of every set optional parameter, per flags word. A `true`
        # parameter exists only as its bit, so it is set by truthiness
        # (`silent=False` leaves it clear, like Pyrogram).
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

            if flag is not None and value is None:
                continue  # an unset optional parameter writes nothing

            if ty == "#":
                buf.write(struct.pack("<I", flags_bits.get(name, 0)))
            elif ty == "int":
                buf.write(struct.pack("<i", int(value or 0)))
            elif ty == "long":
                buf.write(struct.pack("<q", int(value or 0)))
            elif ty == "int128":
                buf.write(int(value or 0).to_bytes(16, "little", signed=True))
            elif ty == "int256":
                buf.write(int(value or 0).to_bytes(32, "little", signed=True))
            elif ty == "double":
                buf.write(struct.pack("<d", float(value or 0)))
            elif ty == "string":
                _write_string(buf, str(value or ""))
            elif ty == "bytes":
                _write_bytes(buf, bytes(value or b""))
            elif ty in ("Bool", "bool"):
                buf.write(struct.pack("<I", _BOOL_TRUE if value else _BOOL_FALSE))
            elif ty == "true":
                pass  # the flag bit alone carries the value
            elif ty.startswith("vector<") or ty.startswith("Vector<"):
                _write_vector(buf, ty, value, ty[7:-1])
            elif ty == "!X":
                # A generic slot (InvokeWithLayer-style): the object itself.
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


def _write_vector(buf: io.BytesIO, ty: str, value: Any, inner: str) -> None:
    items = list(value or [])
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
        # scalars typed as objects (int/long/… kept as strings by the schema)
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
        self.CONSTRUCTOR_ID = constructor_id
        self._bytes = body

    def write(self, boxed: bool = True) -> bytes:
        return (struct.pack("<I", self.CONSTRUCTOR_ID) + self._bytes) if boxed else self._bytes

    def __repr__(self) -> str:
        return f"TLUnknown(id=0x{self.CONSTRUCTOR_ID:08x}, {len(self._bytes)} bytes)"


def read_object(constructor_id: int, body: bytes) -> Any:
    """Parse a response body (everything after its constructor id)."""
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
            inner = ty[7:-1]
            if ty[0] == "V":
                buf.read(4)  # the vector constructor id
            count = _read_int(buf)
            kwargs[name] = [_read_object_value(buf, inner) for _ in range(max(count, 0))]
        else:
            kwargs[name] = _read_object_value(buf, ty)

    return kwargs


def _read_vector(buf: io.BytesIO, inner: str) -> list[Any]:
    """A bare vector: count then items (no constructor id)."""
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
        # an unknown boxed object: swallow the rest of the buffer — inside a
        # stream of same-typed objects the size is unknowable without the
        # schema; the placeholder keeps the remaining bytes.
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

    namespace = definition["ns"]
    name = _pascal(definition["name"])
    qualname = ".".join([*namespace, name]) if namespace else name

    cls = type(
        name,
        (TLObject,),
        {
            "CONSTRUCTOR_ID": definition["id"],
            "QUALNAME": qualname,
            "PARAMS": definition["params"],
            "__module__": f"oxigram.raw.{'.'.join(namespace) if namespace else 'types'}",
            "__qualname__": qualname,
        },
    )
    _CLASS_CACHE[full] = cls
    return cls


def classes_for(namespace: list[str], category: str) -> dict[str, type[TLObject]]:
    """The classes under one namespace ("types" or "functions[.ns]")."""
    out: dict[str, type[TLObject]] = {}
    for definition in _index()["by_full"].values():
        if definition["cat"] != category:
            continue
        if definition["ns"] != namespace:
            continue
        out[_pascal(definition["name"])] = _class_for(definition)
    return out
