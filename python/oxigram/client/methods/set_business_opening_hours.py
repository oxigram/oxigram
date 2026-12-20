"""`Client.set_business_opening_hours` — when your business is open."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import BusinessOpeningHours
    from .. import Client


async def set_business_opening_hours(
    self: Client, opening_hours: BusinessOpeningHours | None = None
) -> bool:
    """Set or remove the opening hours shown on your business profile.

    Needs Telegram Business. User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        opening_hours: The time zone and the spans of the week the business
            is open. ``None``, the default, removes them.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import BusinessOpeningHours, BusinessOpeningHoursInterval

        day = 24 * 60
        await app.set_business_opening_hours(
            BusinessOpeningHours(
                time_zone_name="Europe/Rome",
                opening_hours=[
                    BusinessOpeningHoursInterval(
                        opening_minute=d * day + 9 * 60, closing_minute=d * day + 18 * 60
                    )
                    for d in range(5)
                ],
            )
        )
        ```
    """
    hours = (
        None
        if opening_hours is None
        else {
            "time_zone_name": opening_hours.time_zone_name,
            "opening_hours": [
                {
                    "opening_minute": interval.opening_minute,
                    "closing_minute": interval.closing_minute,
                }
                for interval in opening_hours.opening_hours
            ],
        }
    )
    return bool(await self._call(self._require_client().set_business_opening_hours, hours))
