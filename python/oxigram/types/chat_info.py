"""The full-chat details past Pyrogram 2.0.106 that :meth:`Client.get_chat`
fills: `Birthdate`, `BusinessIntro`, `BusinessLocation`,
`BusinessOpeningHours`, `BusinessOpeningHoursInterval`, `AcceptedGiftTypes`
and `UserRating`."""

from __future__ import annotations

from typing import Any

from .location import Location
from .media import Sticker
from .object import Object


class Birthdate(Object):
    """A user's date of birth (``Chat.birthdate``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        day (int): The day of the month, 1-31.
        month (int): The month, 1-12.
        year (int): The year. ``None`` when the user hides it.
    """

    def __init__(self, *, day: int, month: int, year: int | None = None) -> None:
        self.day = day
        self.month = month
        self.year = year

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Birthdate | None:
        if not data:
            return None
        return cls(day=data.get("day") or 0, month=data.get("month") or 0, year=data.get("year"))


class BusinessIntro(Object):
    """The start page a Telegram Business account shows in an empty chat
    (``Chat.business_intro``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        title (str): The intro's title. ``None`` without one.
        message (str): The intro's text. ``None`` without one.
        sticker (Sticker): The intro's sticker. ``None`` without one.
    """

    def __init__(
        self,
        *,
        title: str | None = None,
        message: str | None = None,
        sticker: Sticker | None = None,
    ) -> None:
        self.title = title
        self.message = message
        self.sticker = sticker

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> BusinessIntro | None:
        if not data:
            return None
        sticker = data.get("sticker")
        return cls(
            title=data.get("title"),
            message=data.get("message"),
            sticker=Sticker(**sticker) if sticker else None,
        )


class BusinessLocation(Object):
    """Where a Telegram Business account is (``Chat.business_location``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        address (str): The business's address.
        location (Location): The business's point on the map. ``None`` when
            only the address is given.
    """

    def __init__(self, *, address: str, location: Location | None = None) -> None:
        self.address = address
        self.location = location

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> BusinessLocation | None:
        if not data:
            return None
        return cls(
            address=data.get("address") or "",
            location=Location._from_dict(data.get("location")),
        )


class BusinessOpeningHoursInterval(Object):
    """A span of the week a business is open, in minutes from Monday 00:00
    (``BusinessOpeningHours.opening_hours``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        opening_minute (int): The minute of the week the business opens,
            ``0`` to ``7 * 24 * 60``.
        closing_minute (int): The minute of the week the business closes,
            ``0`` to ``8 * 24 * 60``.
    """

    def __init__(self, *, opening_minute: int, closing_minute: int) -> None:
        self.opening_minute = opening_minute
        self.closing_minute = closing_minute


class BusinessOpeningHours(Object):
    """When a Telegram Business account is open (``Chat.business_opening_hours``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        time_zone_name (str): The time zone the hours are in, such as
            ``"Europe/Rome"``.
        opening_hours (list[BusinessOpeningHoursInterval]): The spans of the
            week the business is open.
    """

    def __init__(
        self, *, time_zone_name: str, opening_hours: list[BusinessOpeningHoursInterval]
    ) -> None:
        self.time_zone_name = time_zone_name
        self.opening_hours = opening_hours

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> BusinessOpeningHours | None:
        if not data:
            return None
        return cls(
            time_zone_name=data.get("time_zone_name") or "",
            opening_hours=[
                BusinessOpeningHoursInterval(
                    opening_minute=interval.get("opening_minute") or 0,
                    closing_minute=interval.get("closing_minute") or 0,
                )
                for interval in data.get("opening_hours") or []
            ],
        )


class AcceptedGiftTypes(Object):
    """The kinds of gifts a user accepts (``Chat.accepted_gift_types``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        unlimited_gifts (bool): Accepts regular gifts with no supply limit.
        limited_gifts (bool): Accepts limited regular gifts.
        unique_gifts (bool): Accepts unique gifts, and gifts that can be
            upgraded to unique for free.
        premium_subscription (bool): Accepts Telegram Premium subscriptions.
        gifts_from_channels (bool): Accepts unique gifts transferred from
            channels.
    """

    def __init__(
        self,
        *,
        unlimited_gifts: bool,
        limited_gifts: bool,
        unique_gifts: bool,
        premium_subscription: bool,
        gifts_from_channels: bool,
    ) -> None:
        self.unlimited_gifts = unlimited_gifts
        self.limited_gifts = limited_gifts
        self.unique_gifts = unique_gifts
        self.premium_subscription = premium_subscription
        self.gifts_from_channels = gifts_from_channels

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> AcceptedGiftTypes | None:
        if not data:
            return None
        return cls(
            unlimited_gifts=bool(data.get("unlimited_gifts")),
            limited_gifts=bool(data.get("limited_gifts")),
            unique_gifts=bool(data.get("unique_gifts")),
            premium_subscription=bool(data.get("premium_subscription")),
            gifts_from_channels=bool(data.get("gifts_from_channels")),
        )


class UserRating(Object):
    """A user's rating, earned by spending Telegram Stars (``Chat.rating``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        level (int): The user's level: the higher, the more trustworthy a
            buyer of digital goods and services. Can be negative.
        rating (int): The user's rating; the higher, the better.
        current_level_rating (int): The rating the current level starts at.
        next_level_rating (int): The rating the next level starts at.
            ``None`` at the highest level.
    """

    def __init__(
        self,
        *,
        level: int,
        rating: int,
        current_level_rating: int,
        next_level_rating: int | None = None,
    ) -> None:
        self.level = level
        self.rating = rating
        self.current_level_rating = current_level_rating
        self.next_level_rating = next_level_rating

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> UserRating | None:
        if not data:
            return None
        return cls(
            level=data.get("level") or 0,
            rating=data.get("rating") or 0,
            current_level_rating=data.get("current_level_rating") or 0,
            next_level_rating=data.get("next_level_rating"),
        )
