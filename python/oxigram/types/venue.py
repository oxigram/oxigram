"""Venue message media."""

from __future__ import annotations

from typing import Any

from ._from_dict import FromDict
from .location import Location


class Venue(FromDict):
    """A place on the map with a name and an address (``Message.venue``).

    Attributes:
        location (Location): Where the venue is.
        title (str): The venue's name.
        address (str): The venue's address.
        foursquare_id (str): The venue's id on Foursquare, if it has one.
            ``None`` when it is empty.
        foursquare_type (str): The venue's Foursquare category, as sent
            (possibly an empty string).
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

    def json(self) -> dict[str, Any]:
        """This venue as a plain dict.

        Returns:
            A dict with every attribute, ``location`` as a dict too.
        """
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
