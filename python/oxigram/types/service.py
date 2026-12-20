"""Service-message payloads (video chats, Web App data, shared users and chats) and reactions."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .object import Object
from .photo import Photo

if TYPE_CHECKING:
    from .user import User


class VideoChatStarted(Object):
    """A video chat started in the chat (``Message.video_chat_started``).

    It carries no details.
    """

    def __repr__(self) -> str:
        return "VideoChatStarted()"


class VideoChatEnded(Object):
    """A video chat ended (``Message.video_chat_ended``).

    Attributes:
        duration (int): How long the video chat lasted, in seconds.
    """

    def __init__(self, *, duration: int) -> None:
        self.duration = duration

    def __repr__(self) -> str:
        return f"VideoChatEnded(duration={self.duration!r})"


class VideoChatScheduled(Object):
    """A video chat was scheduled (``Message.video_chat_scheduled``).

    Attributes:
        start_date (datetime): When the video chat is set to start, in local
            time.
    """

    def __init__(self, *, start_date: datetime | None) -> None:
        self.start_date = start_date

    def __repr__(self) -> str:
        return f"VideoChatScheduled(start_date={self.start_date!r})"


class VideoChatMembersInvited(Object):
    """Users were invited to the chat's video chat
    (``Message.video_chat_members_invited``).

    Attributes:
        users (list[User]): The invited users.
    """

    def __init__(self, *, users: list[User]) -> None:
        self.users = users

    def __repr__(self) -> str:
        return f"VideoChatMembersInvited(users={self.users!r})"


class WebAppData(Object):
    """Data a Web App sent the bot (``Message.web_app_data``).

    Attributes:
        data (str): The data the Web App sent.
        button_text (str): The text of the keyboard button that opened the
            Web App.
    """

    def __init__(self, *, data: str, button_text: str) -> None:
        self.data = data
        self.button_text = button_text

    def __repr__(self) -> str:
        return f"WebAppData(button_text={self.button_text!r})"


class SharedUser(Object):
    """A user shared through a ``request_users`` button
    (in ``UsersShared.users``).

    The name, username and photo are there only when the button asked for
    them.

    Attributes:
        user_id (int): The user's id.
        first_name (str): The user's first name, if the button asked for it.
        last_name (str): The user's last name, if the button asked for it and
            the user has one.
        username (str): The user's username, if the button asked for it and
            the user has one.
        photo (Photo): The user's profile photo, if the button asked for it
            and the user has one.
    """

    def __init__(
        self,
        *,
        user_id: int,
        first_name: str | None = None,
        last_name: str | None = None,
        username: str | None = None,
        photo: Photo | None = None,
    ) -> None:
        self.user_id = user_id
        self.first_name = first_name
        self.last_name = last_name
        self.username = username
        self.photo = photo

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> SharedUser:
        return cls(
            user_id=data["user_id"],
            first_name=data.get("first_name"),
            last_name=data.get("last_name"),
            username=data.get("username"),
            photo=Photo._from_dict(data.get("photo")),
        )


class UsersShared(Object):
    """The users picked with a ``request_users`` button
    (``Message.users_shared``).

    Attributes:
        request_id (int): The id of the button the users were picked with.
        users (list[SharedUser]): The users picked.
    """

    def __init__(self, *, request_id: int, users: list[SharedUser]) -> None:
        self.request_id = request_id
        self.users = users

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> UsersShared | None:
        if data is None:
            return None
        return cls(
            request_id=data["request_id"],
            users=[SharedUser._from_dict(user) for user in data.get("users") or []],
        )


class ChatShared(Object):
    """The chat picked with a ``request_chat`` button
    (``Message.chat_shared``).

    The title, username and photo are there only when the button asked for
    them.

    Attributes:
        request_id (int): The id of the button the chat was picked with.
        chat_id (int): The chat's id.
        title (str): The chat's title, if the button asked for it.
        username (str): The chat's username, if the button asked for it and
            the chat has one.
        photo (Photo): The chat's photo, if the button asked for it and the
            chat has one.
    """

    def __init__(
        self,
        *,
        request_id: int,
        chat_id: int,
        title: str | None = None,
        username: str | None = None,
        photo: Photo | None = None,
    ) -> None:
        self.request_id = request_id
        self.chat_id = chat_id
        self.title = title
        self.username = username
        self.photo = photo

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> ChatShared | None:
        if data is None:
            return None
        return cls(
            request_id=data["request_id"],
            chat_id=data["chat_id"],
            title=data.get("title"),
            username=data.get("username"),
            photo=Photo._from_dict(data.get("photo")),
        )


class Reaction(Object):
    """A reaction: an emoji or a custom emoji.

    On a message (in ``MessageReactions.reactions``) it also counts how many
    sent it.

    Attributes:
        emoji (str): The emoji. ``None`` for a custom emoji reaction.
        custom_emoji_id (int): The id of the custom emoji (a premium
            feature). ``None`` for a plain emoji reaction.
        count (int): On a message, how many sent this reaction.
        chosen_order (int): On a message the account reacted to with this
            reaction, the order in which the account chose it among its
            reactions. ``None`` when the account didn't choose it.
    """

    def __init__(
        self,
        *,
        emoji: str | None = None,
        custom_emoji_id: int | None = None,
        count: int | None = None,
        chosen_order: int | None = None,
    ) -> None:
        self.emoji = emoji
        self.custom_emoji_id = custom_emoji_id
        self.count = count
        self.chosen_order = chosen_order

    def __repr__(self) -> str:
        return f"Reaction(emoji={self.emoji!r}, count={self.count!r})"


class AvailableReaction(Object):
    """An emoji reaction Telegram offers, as listed by
    :meth:`~oxigram.Client.get_available_reactions`.

    Attributes:
        emoji (str): The reaction's emoji.
        title (str): The reaction's name.
        is_premium (bool): Whether only Premium accounts may send it.
        is_active (bool): Whether it is still offered.
    """

    def __init__(
        self,
        *,
        emoji: str,
        title: str | None = None,
        is_premium: bool | None = None,
        is_active: bool | None = None,
    ) -> None:
        self.emoji = emoji
        self.title = title
        self.is_premium = is_premium
        self.is_active = is_active


class MessageReactions(Object):
    """The reactions a message got (``Message.reactions``).

    Attributes:
        reactions (list[Reaction]): Each reaction with how many sent it.
    """

    def __init__(self, *, reactions: list[Reaction] | None = None) -> None:
        self.reactions = reactions

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> MessageReactions | None:
        if data is None:
            return None
        return cls(reactions=[Reaction(**item) for item in data.get("reactions") or []])


class ChatReactions(Object):
    """The reactions a chat allows: all of them (maybe custom emoji too),
    or only some.

    Attributes:
        all_are_enabled (bool): ``True`` when every reaction is allowed.
            ``None`` when only ``reactions`` are.
        allow_custom_emoji (bool): With ``all_are_enabled``, whether custom
            emoji reactions are allowed too.
        reactions (list[Reaction]): The reactions allowed, when not all of
            them are. ``None`` with ``all_are_enabled``.
    """

    def __init__(
        self,
        *,
        all_are_enabled: bool | None = None,
        allow_custom_emoji: bool | None = None,
        reactions: list[Reaction] | None = None,
    ) -> None:
        self.all_are_enabled = all_are_enabled
        self.allow_custom_emoji = allow_custom_emoji
        self.reactions = reactions

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> ChatReactions | None:
        if data is None:
            return None
        reactions = data.get("reactions")
        return cls(
            all_are_enabled=data.get("all_are_enabled"),
            allow_custom_emoji=data.get("allow_custom_emoji"),
            reactions=[Reaction(**item) for item in reactions] if reactions is not None else None,
        )


class StrippedThumbnail(Object):
    """A tiny inline preview of a photo (Telegram's stripped JPEG bytes).

    Attributes:
        data (bytes): The stripped JPEG bytes.
    """

    def __init__(self, *, data: bytes) -> None:
        self.data = data


def video_chat_scheduled(data: dict[str, Any] | None) -> VideoChatScheduled | None:
    """Build a :class:`VideoChatScheduled` from its schema dict.

    Args:
        data: The schema dict, with ``start_date`` as a Unix timestamp.

    Returns:
        The service payload, or ``None`` when ``data`` is ``None``.
    """
    if data is None:
        return None
    return VideoChatScheduled(start_date=timestamp_to_datetime(data.get("start_date")))
