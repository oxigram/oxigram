"""A bot's connections to Telegram Business accounts, as bots receive them
(past Pyrogram 2.0.106): `BusinessConnection`, `BusinessBotRights` and
`BusinessMessagesDeleted`."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .chat import Chat
from .object import Object
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client


_RIGHTS = (
    "can_reply",
    "can_read_messages",
    "can_delete_sent_messages",
    "can_delete_all_messages",
    "can_edit_name",
    "can_edit_bio",
    "can_edit_profile_photo",
    "can_edit_username",
    "can_change_gift_settings",
    "can_view_gifts_and_stars",
    "can_convert_gifts_to_stars",
    "can_transfer_and_upgrade_gifts",
    "can_transfer_stars",
    "can_manage_stories",
)


class BusinessBotRights(Object):
    """What a business account lets its connected bot do
    (``BusinessConnection.rights``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        can_reply (bool): The bot can send and edit messages in the private
            chats that had incoming messages in the last 24 hours.
        can_read_messages (bool): The bot can mark incoming private messages
            as read.
        can_delete_sent_messages (bool): The bot can delete the messages it
            sent.
        can_delete_all_messages (bool): The bot can delete every private
            message in the chats it manages.
        can_edit_name (bool): The bot can edit the account's first and last
            name.
        can_edit_bio (bool): The bot can edit the account's bio.
        can_edit_profile_photo (bool): The bot can edit the account's profile
            photo.
        can_edit_username (bool): The bot can edit the account's username.
        can_change_gift_settings (bool): The bot can change the account's gift
            privacy settings.
        can_view_gifts_and_stars (bool): The bot can see the account's gifts
            and Telegram Stars.
        can_convert_gifts_to_stars (bool): The bot can convert the account's
            regular gifts to Telegram Stars.
        can_transfer_and_upgrade_gifts (bool): The bot can transfer and
            upgrade the account's gifts.
        can_transfer_stars (bool): The bot can transfer the account's Telegram
            Stars to its own account, or spend them on gifts.
        can_manage_stories (bool): The bot can post, edit and delete stories
            for the account.
    """

    def __init__(
        self,
        *,
        can_reply: bool = False,
        can_read_messages: bool = False,
        can_delete_sent_messages: bool = False,
        can_delete_all_messages: bool = False,
        can_edit_name: bool = False,
        can_edit_bio: bool = False,
        can_edit_profile_photo: bool = False,
        can_edit_username: bool = False,
        can_change_gift_settings: bool = False,
        can_view_gifts_and_stars: bool = False,
        can_convert_gifts_to_stars: bool = False,
        can_transfer_and_upgrade_gifts: bool = False,
        can_transfer_stars: bool = False,
        can_manage_stories: bool = False,
    ) -> None:
        self.can_reply = can_reply
        self.can_read_messages = can_read_messages
        self.can_delete_sent_messages = can_delete_sent_messages
        self.can_delete_all_messages = can_delete_all_messages
        self.can_edit_name = can_edit_name
        self.can_edit_bio = can_edit_bio
        self.can_edit_profile_photo = can_edit_profile_photo
        self.can_edit_username = can_edit_username
        self.can_change_gift_settings = can_change_gift_settings
        self.can_view_gifts_and_stars = can_view_gifts_and_stars
        self.can_convert_gifts_to_stars = can_convert_gifts_to_stars
        self.can_transfer_and_upgrade_gifts = can_transfer_and_upgrade_gifts
        self.can_transfer_stars = can_transfer_stars
        self.can_manage_stories = can_manage_stories

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> BusinessBotRights | None:
        if not data:
            return None
        return cls(**{name: bool(data.get(name)) for name in _RIGHTS})


class BusinessConnection(Update):
    """A bot's connection to a Telegram Business account, which lets the
    bot read and answer the account's private chats.

    :attr:`Client.on_business_connection` gets one when an account
    connects the bot, changes its rights or disconnects it;
    :meth:`Client.get_business_connection` fetches one by its ``id``.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The connection's unique id, which business messages carry
            as ``Message.business_connection_id``.
        user (User): The business account that made the connection.
        user_chat_id (int): The id of the bot's private chat with that
            account.
        date (datetime): When the connection was made, in local time.
        rights (BusinessBotRights): What the account lets the bot do.
            ``None`` when it granted nothing.
        is_enabled (bool): Whether the connection is active; ``False`` once
            the account disconnected the bot.
    """

    def __init__(
        self,
        *,
        id: str,
        user: User | None = None,
        user_chat_id: int | None = None,
        date: datetime | None = None,
        rights: BusinessBotRights | None = None,
        is_enabled: bool = True,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.id = id
        self.user = user
        self.user_chat_id = user_chat_id
        self.date = date
        self.rights = rights
        self.is_enabled = is_enabled

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> BusinessConnection:
        return cls(
            id=data["id"],
            user=User._parse(client, data.get("user")),
            user_chat_id=data.get("user_chat_id"),
            date=timestamp_to_datetime(data.get("date")),
            rights=BusinessBotRights._from_dict(data.get("rights")),
            is_enabled=bool(data.get("is_enabled", True)),
            client=client,
        )


class BusinessMessagesDeleted(Update):
    """Messages were deleted from a chat of a connected business account.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        business_connection_id (str): The id of the business connection.
        chat (Chat): The business account's chat the messages were in. The
            bot may have no access to it.
        message_ids (list[int]): The ids of the deleted messages.
    """

    def __init__(
        self,
        *,
        business_connection_id: str,
        chat: Chat | None = None,
        message_ids: list[int] | None = None,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.business_connection_id = business_connection_id
        self.chat = chat
        self.message_ids = message_ids or []

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> BusinessMessagesDeleted:
        chat = Chat._from_dict(data.get("chat"))
        if chat is not None and client is not None:
            chat._bind(client)
        return cls(
            business_connection_id=data["business_connection_id"],
            chat=chat,
            message_ids=list(data.get("message_ids") or []),
            client=client,
        )
