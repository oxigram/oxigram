"""A user account's business settings past Pyrogram 2.0.106, with TDLib's
names: `BusinessRecipients`, `BusinessGreetingMessageSettings`,
`BusinessAwayMessageSettings` and its schedules, `QuickReplyShortcut`,
`BusinessConnectedBot` and `CloseBirthdayUser`."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import datetime_to_timestamp
from .business import BusinessBotRights
from .chat_info import Birthdate
from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client
    from .message import Message


class BusinessRecipients(Object):
    """The private chats a business feature applies to: the away and
    greeting messages, or the chats a connected bot manages.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        chat_ids (list[int]): Private chats it applies to (or, with
            ``exclude_selected_chats``, doesn't apply to), by user id.
        excluded_chat_ids (list[int]): Private chats it never applies to, by
            user id. Only for the chats a connected bot manages, and only
            with ``exclude_selected_chats`` off.
        select_existing_chats (bool): Applies to every chat that already
            exists.
        select_new_chats (bool): Applies to every new chat.
        select_contacts (bool): Applies to every chat with a contact.
        select_non_contacts (bool): Applies to every chat with a user who
            isn't a contact.
        exclude_selected_chats (bool): Applies to every chat except the
            selected ones, rather than only to them.
    """

    def __init__(
        self,
        *,
        chat_ids: list[int] | None = None,
        excluded_chat_ids: list[int] | None = None,
        select_existing_chats: bool = False,
        select_new_chats: bool = False,
        select_contacts: bool = False,
        select_non_contacts: bool = False,
        exclude_selected_chats: bool = False,
    ) -> None:
        self.chat_ids = chat_ids or []
        self.excluded_chat_ids = excluded_chat_ids or []
        self.select_existing_chats = select_existing_chats
        self.select_new_chats = select_new_chats
        self.select_contacts = select_contacts
        self.select_non_contacts = select_non_contacts
        self.exclude_selected_chats = exclude_selected_chats

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> BusinessRecipients:
        data = data or {}
        return cls(
            chat_ids=list(data.get("chat_ids") or []),
            excluded_chat_ids=list(data.get("excluded_chat_ids") or []),
            select_existing_chats=bool(data.get("select_existing_chats")),
            select_new_chats=bool(data.get("select_new_chats")),
            select_contacts=bool(data.get("select_contacts")),
            select_non_contacts=bool(data.get("select_non_contacts")),
            exclude_selected_chats=bool(data.get("exclude_selected_chats")),
        )

    async def _to_dict(self, client: Client) -> dict[str, Any]:
        return {
            "chat_ids": [await client._resolve_chat_id(chat) for chat in self.chat_ids],
            "excluded_chat_ids": [
                await client._resolve_chat_id(chat) for chat in self.excluded_chat_ids
            ],
            "select_existing_chats": self.select_existing_chats,
            "select_new_chats": self.select_new_chats,
            "select_contacts": self.select_contacts,
            "select_non_contacts": self.select_non_contacts,
            "exclude_selected_chats": self.exclude_selected_chats,
        }


class BusinessGreetingMessageSettings(Object):
    """The greeting message a business sends to a new chat, or to a chat
    that was quiet for a while (:meth:`Client.set_business_greeting_message`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        shortcut_id (int): The quick reply whose messages are sent (see
            :meth:`Client.get_quick_replies`).
        recipients (BusinessRecipients): The chats the greeting goes to.
        inactivity_days (int): How many days a chat must have been quiet
            before the greeting is sent again: 7, 14, 21 or 28.
    """

    def __init__(
        self, *, shortcut_id: int, recipients: BusinessRecipients, inactivity_days: int = 7
    ) -> None:
        self.shortcut_id = shortcut_id
        self.recipients = recipients
        self.inactivity_days = inactivity_days


class BusinessAwayMessageSchedule(Object):
    """When a business sends its away message: one of
    :class:`BusinessAwayMessageScheduleAlways`,
    :class:`BusinessAwayMessageScheduleOutsideOfOpeningHours` and
    :class:`BusinessAwayMessageScheduleCustom`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"always"``, ``"outside_of_opening_hours"`` or
            ``"custom"``.
    """

    def __init__(self, *, type: str) -> None:
        self.type = type

    def _to_dict(self) -> dict[str, Any]:
        return {"type": self.type}


class BusinessAwayMessageScheduleAlways(BusinessAwayMessageSchedule):
    """Send the away message at any time.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"always"``.
    """

    def __init__(self) -> None:
        super().__init__(type="always")


class BusinessAwayMessageScheduleOutsideOfOpeningHours(BusinessAwayMessageSchedule):
    """Send the away message outside the business's opening hours (see
    :meth:`Client.set_business_opening_hours`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"outside_of_opening_hours"``.
    """

    def __init__(self) -> None:
        super().__init__(type="outside_of_opening_hours")


class BusinessAwayMessageScheduleCustom(BusinessAwayMessageSchedule):
    """Send the away message between two dates.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"custom"``.
        start_date (datetime): When the away message starts being sent.
        end_date (datetime): When it stops being sent.
    """

    def __init__(self, *, start_date: datetime, end_date: datetime) -> None:
        super().__init__(type="custom")
        self.start_date = start_date
        self.end_date = end_date

    def _to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "start_date": datetime_to_timestamp(self.start_date),
            "end_date": datetime_to_timestamp(self.end_date),
        }


class BusinessAwayMessageSettings(Object):
    """The away message a business answers with while it is away
    (:meth:`Client.set_business_away_message`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        shortcut_id (int): The quick reply whose messages are sent (see
            :meth:`Client.get_quick_replies`).
        recipients (BusinessRecipients): The chats the away message goes to.
        schedule (BusinessAwayMessageSchedule): When it is sent.
        offline_only (bool): Only send it while the account is offline.
    """

    def __init__(
        self,
        *,
        shortcut_id: int,
        recipients: BusinessRecipients,
        schedule: BusinessAwayMessageSchedule,
        offline_only: bool = False,
    ) -> None:
        self.shortcut_id = shortcut_id
        self.recipients = recipients
        self.schedule = schedule
        self.offline_only = offline_only


class QuickReplyShortcut(Object):
    """A quick reply of a business account: messages saved under a name,
    sent by typing ``/name`` (:meth:`Client.get_quick_replies`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (int): The quick reply's id, as
            :meth:`Client.get_quick_reply_messages` takes it.
        name (str): The name it is sent by, without ``/``.
        first_message (Message): Its first message. ``None`` if it wasn't
            sent along.
        message_count (int): How many messages it sends.
    """

    def __init__(
        self,
        *,
        id: int,
        name: str,
        first_message: Message | None = None,
        message_count: int = 0,
    ) -> None:
        self.id = id
        self.name = name
        self.first_message = first_message
        self.message_count = message_count

    @classmethod
    async def _parse(cls, client: Client, data: dict[str, Any]) -> QuickReplyShortcut:
        from .message import Message

        first = data.get("first_message")
        return cls(
            id=data.get("id") or 0,
            name=data.get("name") or "",
            first_message=await Message._parse(client, first, replies=0) if first else None,
            message_count=data.get("message_count") or 0,
        )


class BusinessConnectedBot(Object):
    """A bot connected to a business account, which reads and answers its
    private chats (:meth:`Client.get_connected_bots`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        bot (User): The bot.
        recipients (BusinessRecipients): The private chats the bot manages.
        rights (BusinessBotRights): What the bot may do in them.
    """

    def __init__(
        self,
        *,
        bot: User,
        recipients: BusinessRecipients,
        rights: BusinessBotRights | None = None,
    ) -> None:
        self.bot = bot
        self.recipients = recipients
        self.rights = rights

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> BusinessConnectedBot:
        return cls(
            bot=User._parse(client, data.get("bot")) or User(id=0),
            recipients=BusinessRecipients._from_dict(data.get("recipients")),
            rights=BusinessBotRights._from_dict(data.get("rights")),
        )


class CloseBirthdayUser(Object):
    """A contact whose birthday is today or in the next days
    (:meth:`Client.get_birthdays`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        user (User): The contact.
        birthdate (Birthdate): The contact's date of birth.
    """

    def __init__(self, *, user: User, birthdate: Birthdate) -> None:
        self.user = user
        self.birthdate = birthdate

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> CloseBirthdayUser:
        return cls(
            user=User._parse(client, data.get("user")) or User(id=0),
            birthdate=Birthdate._from_dict(data.get("birthdate")) or Birthdate(day=0, month=0),
        )
