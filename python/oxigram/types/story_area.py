"""Clickable areas on a story (past Pyrogram 2.0.106): a place, a venue,
a reaction, a channel post, a link, the weather or a unique gift, each at
a `StoryAreaPosition`."""

from __future__ import annotations

from typing import Any, ClassVar

from .object import Object
from .service import Reaction


class StoryAreaPosition(Object):
    """Where an area sits on a story: its center (``x``, ``y``) and size
    (``width``, ``height``) in percent of the media's width and height,
    clockwise ``rotation`` in degrees, and ``corner_radius`` in percent of
    the media's width."""

    def __init__(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        rotation: float = 0.0,
        corner_radius: float | None = None,
    ) -> None:
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.rotation = rotation
        self.corner_radius = corner_radius

    def _to_dict(self) -> dict[str, Any]:
        return {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "rotation": self.rotation,
            "corner_radius": self.corner_radius,
        }


class LocationAddress(Object):
    """The address of a story's location area."""

    def __init__(
        self,
        country_code: str,
        state: str | None = None,
        city: str | None = None,
        street: str | None = None,
    ) -> None:
        self.country_code = country_code
        self.state = state
        self.city = city
        self.street = street


class StoryArea(Object):
    """The base of the story areas: every one has a ``position``."""

    _type: ClassVar[str] = ""

    def __init__(self, position: StoryAreaPosition) -> None:
        self.position = position

    def _fields(self) -> dict[str, Any]:
        return {}

    def _to_dict(self) -> dict[str, Any]:
        return {"type": self._type, "position": self.position._to_dict(), **self._fields()}

    @staticmethod
    def _from_dict(data: dict[str, Any]) -> StoryArea | None:
        cls = _AREA_TYPES.get(data.get("type") or "")
        if cls is None:
            return None
        position = StoryAreaPosition(**data["position"])
        return cls._parse(position, data)

    @classmethod
    def _parse(cls, position: StoryAreaPosition, data: dict[str, Any]) -> StoryArea:
        raise NotImplementedError


class StoryAreaLocation(StoryArea):
    """A place on a map."""

    _type = "location"

    def __init__(
        self,
        position: StoryAreaPosition,
        latitude: float,
        longitude: float,
        address: LocationAddress | None = None,
    ) -> None:
        super().__init__(position)
        self.latitude = latitude
        self.longitude = longitude
        self.address = address

    def _fields(self) -> dict[str, Any]:
        address = self.address
        return {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "address": vars(address) if address is not None else None,
        }

    @classmethod
    def _parse(cls, position: StoryAreaPosition, data: dict[str, Any]) -> StoryArea:
        address = data.get("address")
        return cls(
            position,
            data.get("latitude") or 0.0,
            data.get("longitude") or 0.0,
            LocationAddress(**address) if address else None,
        )


class StoryAreaVenue(StoryArea):
    """A venue. To tag one an inline bot (such as @foursquare) found, pass
    its ``query_id`` and ``result_id`` instead of the details."""

    _type = "venue"

    def __init__(
        self,
        position: StoryAreaPosition,
        latitude: float = 0.0,
        longitude: float = 0.0,
        title: str = "",
        address: str = "",
        provider: str = "",
        venue_id: str = "",
        venue_type: str = "",
        query_id: int | None = None,
        result_id: str | None = None,
    ) -> None:
        super().__init__(position)
        self.latitude = latitude
        self.longitude = longitude
        self.title = title
        self.address = address
        self.provider = provider
        self.venue_id = venue_id
        self.venue_type = venue_type
        self.query_id = query_id
        self.result_id = result_id

    def _fields(self) -> dict[str, Any]:
        return {key: value for key, value in vars(self).items() if key != "position"}

    @classmethod
    def _parse(cls, position: StoryAreaPosition, data: dict[str, Any]) -> StoryArea:
        return cls(
            position,
            data.get("latitude") or 0.0,
            data.get("longitude") or 0.0,
            data.get("title") or "",
            data.get("address") or "",
            data.get("provider") or "",
            data.get("venue_id") or "",
            data.get("venue_type") or "",
        )


class StoryAreaSuggestedReaction(StoryArea):
    """A reaction viewers can tap: an emoji (``str``) or a custom emoji id
    (``int``), drawn on a dark background or flipped if asked."""

    _type = "suggested_reaction"

    def __init__(
        self,
        position: StoryAreaPosition,
        reaction: str | int | Reaction,
        is_dark: bool = False,
        is_flipped: bool = False,
    ) -> None:
        super().__init__(position)
        if isinstance(reaction, Reaction):
            self.reaction = reaction
        elif isinstance(reaction, int):
            self.reaction = Reaction(custom_emoji_id=reaction)
        else:
            self.reaction = Reaction(emoji=reaction)
        self.is_dark = is_dark
        self.is_flipped = is_flipped

    def _fields(self) -> dict[str, Any]:
        reaction = self.reaction
        return {
            "reaction": {"custom_emoji_id": reaction.custom_emoji_id}
            if reaction.custom_emoji_id is not None
            else {"emoji": reaction.emoji},
            "is_dark": self.is_dark,
            "is_flipped": self.is_flipped,
        }

    @classmethod
    def _parse(cls, position: StoryAreaPosition, data: dict[str, Any]) -> StoryArea:
        return cls(
            position,
            Reaction(**(data.get("reaction") or {})),
            bool(data.get("is_dark")),
            bool(data.get("is_flipped")),
        )


class StoryAreaChannelPost(StoryArea):
    """A post of a channel, opened when tapped."""

    _type = "channel_post"

    def __init__(self, position: StoryAreaPosition, chat_id: int | str, message_id: int) -> None:
        super().__init__(position)
        self.chat_id = chat_id
        self.message_id = message_id

    def _fields(self) -> dict[str, Any]:
        return {"chat_id": self.chat_id, "message_id": self.message_id}

    @classmethod
    def _parse(cls, position: StoryAreaPosition, data: dict[str, Any]) -> StoryArea:
        return cls(position, data["chat_id"], data["message_id"])


class StoryAreaLink(StoryArea):
    """A link."""

    _type = "link"

    def __init__(self, position: StoryAreaPosition, url: str) -> None:
        super().__init__(position)
        self.url = url

    def _fields(self) -> dict[str, Any]:
        return {"url": self.url}

    @classmethod
    def _parse(cls, position: StoryAreaPosition, data: dict[str, Any]) -> StoryArea:
        return cls(position, data.get("url") or "")


class StoryAreaWeather(StoryArea):
    """The weather: an emoji, the ``temperature`` in °C and the
    background ``color`` (ARGB)."""

    _type = "weather"

    def __init__(
        self, position: StoryAreaPosition, emoji: str, temperature: float, color: int
    ) -> None:
        super().__init__(position)
        self.emoji = emoji
        self.temperature = temperature
        self.color = color

    def _fields(self) -> dict[str, Any]:
        return {"emoji": self.emoji, "temperature": self.temperature, "color": self.color}

    @classmethod
    def _parse(cls, position: StoryAreaPosition, data: dict[str, Any]) -> StoryArea:
        return cls(
            position,
            data.get("emoji") or "",
            data.get("temperature") or 0.0,
            data.get("color") or 0,
        )


class StoryAreaUniqueGift(StoryArea):
    """A unique (collectible) gift, by its ``slug``."""

    _type = "unique_gift"

    def __init__(self, position: StoryAreaPosition, slug: str) -> None:
        super().__init__(position)
        self.slug = slug

    def _fields(self) -> dict[str, Any]:
        return {"slug": self.slug}

    @classmethod
    def _parse(cls, position: StoryAreaPosition, data: dict[str, Any]) -> StoryArea:
        return cls(position, data.get("slug") or "")


_AREA_TYPES: dict[str, type[StoryArea]] = {
    cls._type: cls
    for cls in (
        StoryAreaLocation,
        StoryAreaVenue,
        StoryAreaSuggestedReaction,
        StoryAreaChannelPost,
        StoryAreaLink,
        StoryAreaWeather,
        StoryAreaUniqueGift,
    )
}
