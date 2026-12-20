"""Location message media."""

from __future__ import annotations

from typing import Any

from ._from_dict import FromDict


class Location(FromDict):
    """A point on the map, as a message (``Message.location``) or a venue carries it.

    A live location, one its sender keeps updating, is a location too, with
    ``live_period`` set. Under the shims a live location message has no
    media, as in Pyrogram 2.0.106.

    Attributes:
        longitude (float): The point's longitude, in degrees.
        latitude (float): The point's latitude, in degrees.
        horizontal_accuracy (float): The radius of uncertainty around the
            point, in meters. ``None`` when not given. New in oxigram, past
            Pyrogram 2.0.106.
        live_period (int): For a live location, for how many seconds from
            the message's date it can be updated (``0x7FFFFFFF`` for
            indefinitely). ``None`` for a static location. New in oxigram,
            past Pyrogram 2.0.106.
        heading (int): For a live location, the direction its sender moves
            in, in degrees (1-360). ``None`` when not given. New in oxigram,
            past Pyrogram 2.0.106.
        proximity_alert_radius (int): For a live location, how close, in
            meters, another chat member must come for a proximity alert.
            ``None`` when not set. New in oxigram, past Pyrogram 2.0.106.
    """

    def __init__(
        self,
        *,
        longitude: float | None = None,
        latitude: float | None = None,
        horizontal_accuracy: float | None = None,
        live_period: int | None = None,
        heading: int | None = None,
        proximity_alert_radius: int | None = None,
        **_extra: Any,
    ) -> None:
        self.longitude = longitude
        self.latitude = latitude
        self.horizontal_accuracy = horizontal_accuracy
        self.live_period = live_period
        self.heading = heading
        self.proximity_alert_radius = proximity_alert_radius

    def json(self) -> dict[str, Any]:
        """This location as a plain dict.

        Returns:
            A dict with ``longitude`` and ``latitude``, plus whichever of
            ``horizontal_accuracy``, ``live_period``, ``heading`` and
            ``proximity_alert_radius`` are set.
        """
        out: dict[str, Any] = {"longitude": self.longitude, "latitude": self.latitude}
        for key in ("horizontal_accuracy", "live_period", "heading", "proximity_alert_radius"):
            value = getattr(self, key)
            if value is not None:
                out[key] = value
        return out

    def __repr__(self) -> str:
        return f"Location(latitude={self.latitude!r}, longitude={self.longitude!r})"


__all__ = ["Location"]
