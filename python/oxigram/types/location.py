"""Location message media."""

from __future__ import annotations

from typing import Any

from ._from_dict import FromDict


class Location(FromDict):
    """A point on the map, as a message (``Message.location``) or a venue carries it.

    Attributes:
        longitude (float): The point's longitude, in degrees.
        latitude (float): The point's latitude, in degrees.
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

    def json(self) -> dict[str, Any]:
        """This location as a plain dict.

        Returns:
            A dict with ``longitude`` and ``latitude``.
        """
        return {"longitude": self.longitude, "latitude": self.latitude}

    def __repr__(self) -> str:
        return f"Location(latitude={self.latitude!r}, longitude={self.longitude!r})"


__all__ = ["Location"]
