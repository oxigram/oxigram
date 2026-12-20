"""`Client.set_business_location` — where your business is."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import BusinessLocation
    from .. import Client


async def set_business_location(self: Client, location: BusinessLocation | None = None) -> bool:
    """Set or remove the address shown on your business profile.

    Needs Telegram Business. User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        location: The address, and optionally its point on the map. ``None``,
            the default, removes it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import BusinessLocation, Location

        await app.set_business_location(
            BusinessLocation(
                address="Via Roma 1, Milan",
                location=Location(latitude=45.4642, longitude=9.19),
            )
        )
        ```
    """
    if location is None:
        return bool(await self._call(self._require_client().set_business_location))
    point = location.location
    return bool(
        await self._call(
            self._require_client().set_business_location,
            location.address,
            point.latitude if point is not None else None,
            point.longitude if point is not None else None,
        )
    )
