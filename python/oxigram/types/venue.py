"""Venue message media.

Pyrogram's ``Venue`` — built from the native schema dicts, the fields
Pyrogram's ``Venue._parse`` sets.
"""

from __future__ import annotations

from typing import Any

from .location import Location


class Venue:
    """A venue.

    Parameters:
        location (:obj:`~oxigram.types.Location`):
            Venue location.

        title (``str``):
            Name of the venue.

        address (``str``):
            Address of the venue.

        foursquare_id (``str``, *optional*):
            Foursquare identifier of the venue.

        foursquare_type (``str``, *optional*):
            Foursquare type of the venue (for example,
            ``"arts_entertainment/default"``, ``"arts_entertainment/aquarium"``
            or ``"food/icecream"``).
    """

    def __init__(
        self,
        *,
        location: Location | dict[str, Any] | None = None,
        title: str | None = None,
        address: str | None = None,
        foursquare_id: str | None = None,
        foursquare_type: str | None = None,
        **_extra: Any,
    ) -> None:
        self.location: Location | None = (
            location if isinstance(location, Location) or location is None else Location(**location)
        )
        self.title = title
        self.address = address
        self.foursquare_id = foursquare_id
        self.foursquare_type = foursquare_type

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Venue | None:
        if data is None:
            return None
        return cls(**data)

    def json(self) -> dict[str, Any]:
        return {
            "location": self.location.json() if self.location else None,
            "title": self.title,
            "address": self.address,
            "foursquare_id": self.foursquare_id,
            "foursquare_type": self.foursquare_type,
        }

    def __repr__(self) -> str:
        return f"Venue(title={self.title!r}, address={self.address!r})"


__all__ = ["Venue"]
