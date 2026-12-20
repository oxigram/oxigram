"""Clickable areas on a story (past Pyrogram 2.0.106): a place, a venue,
a reaction, a channel post, a link, the weather or a unique gift, each at
a `StoryAreaPosition`."""

from __future__ import annotations

from typing import Any, ClassVar

from .object import Object
from .service import Reaction


class StoryAreaPosition(Object):
    """Where a clickable area sits on a story.

    Coordinates and sizes are percentages of the story media's width and
    height, so they don't depend on its resolution. New past Pyrogram
    2.0.106, like stories.

    Attributes:
        x (float): The horizontal position of the area's center, in percent
            of the media's width.
        y (float): The vertical position of the area's center, in percent of
            the media's height.
        width (float): The area's width, in percent of the media's width.
        height (float): The area's height, in percent of the media's height.
        rotation (float): The area's clockwise rotation, in degrees.
        corner_radius (float): The radius of the area's rounded corners, in
            percent of the media's width; ``None`` for square corners.
    """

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
    """The address of a story's location area.

    Attributes:
        country_code (str): The country, as a two-letter ISO 3166-1 alpha-2
            code.
        state (str): The state or region.
        city (str): The city.
        street (str): The street.
    """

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
    """A clickable area on a story.

    The base of the ``StoryArea*`` classes: pass a list of those as the
    ``areas`` of :meth:`Client.send_story` or :meth:`Client.edit_story`, and
    read them back from :attr:`~oxigram.types.Story.areas`. Areas of kinds
    oxigram doesn't know are left out of received stories. New past Pyrogram
    2.0.106, like stories.

    Attributes:
        position (StoryAreaPosition): Where the area sits on the story.
    """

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
    """A story area marking a place on the map.

    Attributes:
        position (StoryAreaPosition): Where the area sits on the story.
        latitude (float): The place's latitude in degrees.
        longitude (float): The place's longitude in degrees.
        address (LocationAddress): The place's address, if given.
    """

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
    """A story area tagging a venue.

    Give the venue's details, or, to tag a venue an inline bot (such as
    @foursquare) found, its ``query_id`` and ``result_id`` instead: when both
    of those are given, the details are not sent.

    Attributes:
        position (StoryAreaPosition): Where the area sits on the story.
        latitude (float): The venue's latitude in degrees.
        longitude (float): The venue's longitude in degrees.
        title (str): The venue's name.
        address (str): The venue's address.
        provider (str): The venue database the venue comes from, such as
            ``"foursquare"``.
        venue_id (str): The venue's id in that database.
        venue_type (str): The venue's type in that database.
        query_id (int): The id of the inline query whose result is the
            venue. Only read when sending; ``None`` on received stories.
        result_id (str): The id of that inline query's result. Only read
            when sending; ``None`` on received stories.
    """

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
    """A story area showing a reaction that viewers can tap to react with.

    Attributes:
        position (StoryAreaPosition): Where the area sits on the story.
        reaction (Reaction): The reaction. The constructor also takes an
            emoji (``str``) or a custom emoji id (``int``) and wraps it in a
            :class:`~oxigram.types.Reaction`.
        is_dark (bool): Draw the reaction on a dark background.
        is_flipped (bool): Draw the reaction's bubble flipped.
    """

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
    """A story area showing a channel post, opened when tapped.

    Attributes:
        position (StoryAreaPosition): Where the area sits on the story.
        chat_id (int | str): The channel: a numeric chat id or a username
            (with or without ``@``). Received stories hold the numeric id.
        message_id (int): The id of the post in the channel.
    """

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
    """A story area holding a link, opened when tapped.

    Attributes:
        position (StoryAreaPosition): Where the area sits on the story.
        url (str): The link's address.
    """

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
    """A story area showing the weather.

    Attributes:
        position (StoryAreaPosition): Where the area sits on the story.
        emoji (str): The emoji showing the weather.
        temperature (float): The temperature in degrees Celsius.
        color (int): The background color, as an ARGB integer.
    """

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
    """A story area showing a unique (collectible) gift.

    Attributes:
        position (StoryAreaPosition): Where the area sits on the story.
        slug (str): The gift's slug, the name in its link.
    """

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
