"""The ``_from_dict`` constructor shared by the plain schema types."""

from __future__ import annotations

from typing import Any, TypeVar

from .object import Object

_T = TypeVar("_T", bound="FromDict")


class FromDict(Object):
    """Adds ``_from_dict``: the type built from its schema dict's keys, or
    ``None`` for a missing (``None``) dict."""

    @classmethod
    def _from_dict(cls: type[_T], data: dict[str, Any] | None) -> _T | None:
        if data is None:
            return None
        return cls(**data)
