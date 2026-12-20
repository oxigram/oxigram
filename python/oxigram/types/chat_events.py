"""Chat events, past Pyrogram 2.0.106: `ChatBackground` with its
`BackgroundType` and `BackgroundFill` kinds, and the `WriteAccessAllowed`,
`ProximityAlertTriggered`, `MessageAutoDeleteTimerChanged`, `ChatOwnerLeft`,
`ChatOwnerChanged`, `PaidMessagePriceChanged`, `DirectMessagePriceChanged` and
`PaidMessagesWaived` service messages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .media import Document
from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client


class BackgroundFill(Object):
    """How a background is filled with its colors:
    :class:`BackgroundFillSolid`, :class:`BackgroundFillGradient` or
    :class:`BackgroundFillFreeformGradient`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"solid"``, ``"gradient"`` or ``"freeform_gradient"``.
    """

    type: str

    @staticmethod
    def _from_dict(data: dict[str, Any] | None) -> BackgroundFill | None:
        kind = (data or {}).get("type")
        if data is None or kind is None:
            return None
        if kind == "solid":
            return BackgroundFillSolid(color=data.get("color") or 0)
        if kind == "gradient":
            return BackgroundFillGradient(
                top_color=data.get("top_color") or 0,
                bottom_color=data.get("bottom_color") or 0,
                rotation_angle=data.get("rotation_angle") or 0,
            )
        if kind == "freeform_gradient":
            return BackgroundFillFreeformGradient(colors=list(data.get("colors") or []))
        return None


class BackgroundFillSolid(BackgroundFill):
    """A background filled with one color.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"solid"``.
        color (int): The color, in RGB24 format.
    """

    def __init__(self, *, color: int) -> None:
        self.type = "solid"
        self.color = color


class BackgroundFillGradient(BackgroundFill):
    """A background filled with a gradient of two colors.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"gradient"``.
        top_color (int): The gradient's top color, in RGB24 format.
        bottom_color (int): The gradient's bottom color, in RGB24 format.
        rotation_angle (int): The gradient's clockwise rotation, in degrees
            (0-359).
    """

    def __init__(self, *, top_color: int, bottom_color: int, rotation_angle: int = 0) -> None:
        self.type = "gradient"
        self.top_color = top_color
        self.bottom_color = bottom_color
        self.rotation_angle = rotation_angle


class BackgroundFillFreeformGradient(BackgroundFill):
    """A background filled with a freeform gradient, which rotates after every
    message in the chat.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"freeform_gradient"``.
        colors (list[int]): The 3 or 4 base colors of the gradient, in RGB24
            format.
    """

    def __init__(self, *, colors: list[int]) -> None:
        self.type = "freeform_gradient"
        self.colors = colors


class BackgroundType(Object):
    """The kind of a chat background: :class:`BackgroundTypeFill`,
    :class:`BackgroundTypeWallpaper`, :class:`BackgroundTypePattern` or
    :class:`BackgroundTypeChatTheme`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"fill"``, ``"wallpaper"``, ``"pattern"`` or
            ``"chat_theme"``.
    """

    type: str

    @staticmethod
    def _from_dict(data: dict[str, Any] | None) -> BackgroundType | None:
        kind = (data or {}).get("type")
        if data is None or kind is None:
            return None
        document = data.get("document")
        if kind == "fill":
            return BackgroundTypeFill(
                fill=BackgroundFill._from_dict(data.get("fill")),
                dark_theme_dimming=data.get("dark_theme_dimming") or 0,
            )
        if kind == "wallpaper":
            return BackgroundTypeWallpaper(
                document=Document(**document) if document else None,
                dark_theme_dimming=data.get("dark_theme_dimming") or 0,
                is_blurred=bool(data.get("is_blurred")),
                is_moving=bool(data.get("is_moving")),
            )
        if kind == "pattern":
            return BackgroundTypePattern(
                document=Document(**document) if document else None,
                fill=BackgroundFill._from_dict(data.get("fill")),
                intensity=data.get("intensity") or 0,
                is_inverted=bool(data.get("is_inverted")),
                is_moving=bool(data.get("is_moving")),
            )
        if kind == "chat_theme":
            return BackgroundTypeChatTheme(theme_name=data.get("theme_name") or "")
        return None


class BackgroundTypeFill(BackgroundType):
    """A background filled with colors only.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"fill"``.
        fill (BackgroundFill): How the background is filled. ``None`` if the
            background has no colors.
        dark_theme_dimming (int): How much the background is dimmed in dark
            themes, as a percentage (0-100).
    """

    def __init__(self, *, fill: BackgroundFill | None, dark_theme_dimming: int = 0) -> None:
        self.type = "fill"
        self.fill = fill
        self.dark_theme_dimming = dark_theme_dimming


class BackgroundTypeWallpaper(BackgroundType):
    """A background that is a wallpaper image (JPEG).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"wallpaper"``.
        document (Document): The wallpaper's file.
        dark_theme_dimming (int): How much the background is dimmed in dark
            themes, as a percentage (0-100).
        is_blurred (bool): Whether the wallpaper is shown downscaled and
            blurred.
        is_moving (bool): Whether the background moves slightly when the
            device is tilted.
    """

    def __init__(
        self,
        *,
        document: Document | None,
        dark_theme_dimming: int = 0,
        is_blurred: bool = False,
        is_moving: bool = False,
    ) -> None:
        self.type = "wallpaper"
        self.document = document
        self.dark_theme_dimming = dark_theme_dimming
        self.is_blurred = is_blurred
        self.is_moving = is_moving


class BackgroundTypePattern(BackgroundType):
    """A background that is a pattern (PNG or TGV) drawn over a fill.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"pattern"``.
        document (Document): The pattern's file.
        fill (BackgroundFill): The fill the pattern is drawn over. ``None`` if
            the background has no colors.
        intensity (int): How strongly the pattern shows over the fill, as a
            percentage (0-100).
        is_inverted (bool): Whether the fill applies to the pattern itself,
            everything else being black (dark themes only).
        is_moving (bool): Whether the background moves slightly when the
            device is tilted.
    """

    def __init__(
        self,
        *,
        document: Document | None,
        fill: BackgroundFill | None,
        intensity: int = 0,
        is_inverted: bool = False,
        is_moving: bool = False,
    ) -> None:
        self.type = "pattern"
        self.document = document
        self.fill = fill
        self.intensity = intensity
        self.is_inverted = is_inverted
        self.is_moving = is_moving


class BackgroundTypeChatTheme(BackgroundType):
    """A background taken from a built-in chat theme.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"chat_theme"``.
        theme_name (str): The theme's name, usually an emoji.
    """

    def __init__(self, *, theme_name: str) -> None:
        self.type = "chat_theme"
        self.theme_name = theme_name


class ChatBackground(Object):
    """A chat background: the service message of a background set in the chat
    (``Message.chat_background_set``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (BackgroundType): What the background is.
    """

    def __init__(self, *, type: BackgroundType | None) -> None:
        self.type = type

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ChatBackground:
        return cls(type=BackgroundType._from_dict(data.get("type")))


class WriteAccessAllowed(Object):
    """The service message of a user allowing a bot to write to them, or of
    the bot's owner inviting the user to the private chat with the bot
    (``Message.write_access_allowed``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        from_request (bool): Whether the user accepted a Web App's explicit
            request for it. ``None`` otherwise.
        web_app_name (str): The name of the Web App whose launch from a link
            granted it. ``None`` otherwise.
        from_attachment_menu (bool): Whether adding the bot to the attachment
            or side menu granted it. ``None`` otherwise.
        inviter (User): The bot's owner, when they invited the user to the
            private chat with the bot (see :meth:`Client.invite_users_to_bot`).
            ``None`` otherwise.
    """

    def __init__(
        self,
        *,
        from_request: bool | None = None,
        web_app_name: str | None = None,
        from_attachment_menu: bool | None = None,
        inviter: User | None = None,
    ) -> None:
        self.from_request = from_request
        self.web_app_name = web_app_name
        self.from_attachment_menu = from_attachment_menu
        self.inviter = inviter

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> WriteAccessAllowed:
        return cls(
            from_request=data.get("from_request"),
            web_app_name=data.get("web_app_name"),
            from_attachment_menu=data.get("from_attachment_menu"),
            inviter=User._parse(client, data.get("inviter")),
        )


class ProximityAlertTriggered(Object):
    """The service message of a user, sharing their live location, coming
    within another user's proximity alert distance
    (``Message.proximity_alert_triggered``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        traveler (User): The user who came close.
        watcher (User): The user who set the alert.
        distance (int): The distance between them, in meters.
    """

    def __init__(self, *, traveler: User | None, watcher: User | None, distance: int) -> None:
        self.traveler = traveler
        self.watcher = watcher
        self.distance = distance

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ProximityAlertTriggered:
        return cls(
            traveler=User._parse(client, data.get("traveler")),
            watcher=User._parse(client, data.get("watcher")),
            distance=data.get("distance") or 0,
        )


class MessageAutoDeleteTimerChanged(Object):
    """The service message of the chat's auto-delete timer changing
    (``Message.message_auto_delete_timer_changed``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        message_auto_delete_time (int): How long new messages last before
            they're deleted, in seconds; 0 when the timer is off.
    """

    def __init__(self, *, message_auto_delete_time: int) -> None:
        self.message_auto_delete_time = message_auto_delete_time

    @classmethod
    def _from_dict(
        cls, client: Client | None, data: dict[str, Any]
    ) -> MessageAutoDeleteTimerChanged:
        return cls(message_auto_delete_time=data.get("message_auto_delete_time") or 0)


class ChatOwnerLeft(Object):
    """The service message of the chat's owner leaving it
    (``Message.chat_owner_left``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        new_owner (User): The user who becomes the owner unless the previous
            one returns. ``None`` if nobody was named.
    """

    def __init__(self, *, new_owner: User | None = None) -> None:
        self.new_owner = new_owner

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ChatOwnerLeft:
        return cls(new_owner=User._parse(client, data.get("new_owner")))


class ChatOwnerChanged(Object):
    """The service message of the chat's ownership passing to another user
    (``Message.chat_owner_changed``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        new_owner (User): The new owner.
    """

    def __init__(self, *, new_owner: User | None) -> None:
        self.new_owner = new_owner

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ChatOwnerChanged:
        return cls(new_owner=User._parse(client, data.get("new_owner")))


class PaidMessagePriceChanged(Object):
    """The service message of a change in the price of messages in a
    supergroup (``Message.paid_message_price_changed``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        paid_message_star_count (int): How many Telegram Stars members who
            aren't administrators now pay for each message they send.
    """

    def __init__(self, *, paid_message_star_count: int) -> None:
        self.paid_message_star_count = paid_message_star_count

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> PaidMessagePriceChanged:
        return cls(paid_message_star_count=data.get("paid_message_star_count") or 0)


class DirectMessagePriceChanged(Object):
    """The service message of a change in the price of direct messages to a
    channel (``Message.direct_message_price_changed``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        are_direct_messages_enabled (bool): Whether the channel accepts direct
            messages.
        direct_message_star_count (int): How many Telegram Stars users now pay
            for each direct message, unless exempted by an administrator.
    """

    def __init__(
        self, *, are_direct_messages_enabled: bool, direct_message_star_count: int = 0
    ) -> None:
        self.are_direct_messages_enabled = are_direct_messages_enabled
        self.direct_message_star_count = direct_message_star_count

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> DirectMessagePriceChanged:
        return cls(
            are_direct_messages_enabled=bool(data.get("are_direct_messages_enabled")),
            direct_message_star_count=data.get("direct_message_star_count") or 0,
        )


class PaidMessagesWaived(Object):
    """The service message of the sender using the other user's link, which
    lets them send messages without paying Telegram Stars
    (``Message.paid_messages_waived``). It holds no information.

    New in oxigram, past Pyrogram 2.0.106.
    """

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> PaidMessagesWaived:
        return cls()
