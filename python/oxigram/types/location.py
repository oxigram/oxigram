"""Location message media.

Pyrogram's ``Location`` — built from the native schema dicts, the fields
Pyrogram's ``Location._parse`` sets.
"""

from __future__ import annotations

from typing import Any


class Location:
    """A point on the map.

    Parameters:
        longitude (``float``):
            Longitude as defined by sender.

        latitude (``float``):
            Latitude as defined by sender.
    """

    def __init__(
        self,
        *,
        longitude: float | None = None,
        latitude: float | None = None,
        **_extra: Any,
    ) -> None:
        self.longitude = longitude
        self.latitude = latitude

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Location | None:
        if data is None:
            return None
        return cls(**data)

    def json(self) -> dict[str, Any]:
        return {"longitude": self.longitude, "latitude": self.latitude}

    def __repr__(self) -> str:
        return f"Location(latitude={self.latitude!r}, longitude={self.longitude!r})"


__all__ = ["Location"]
