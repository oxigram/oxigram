"""Admin log events and the filter that picks them."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import ChatEventAction
from ..utils import timestamp_to_datetime
from .object import Object

if TYPE_CHECKING:
    from datetime import datetime

    from ..client import Client
    from .user import User

# The fields each action sets, by their kind.
_MESSAGES = (
    "deleted_message",
    "old_message",
    "new_message",
    "stopped_poll",
    "pinned_message",
    "unpinned_message",
)
_MEMBERS = (
    "invited_member",
    "old_administrator_privileges",
    "new_administrator_privileges",
    "old_member_permissions",
    "new_member_permissions",
)
_LINKS = ("old_invite_link", "new_invite_link", "revoked_invite_link", "deleted_invite_link")
_CHATS = ("old_linked_chat", "new_linked_chat")
_PHOTOS = ("old_photo", "new_photo")
_PERMISSIONS = ("old_chat_permissions", "new_chat_permissions")
_PLAIN = (
    "old_description",
    "new_description",
    "old_history_ttl",
    "new_history_ttl",
    "old_title",
    "new_title",
    "old_username",
    "new_username",
    "invites_enabled",
    "history_hidden",
    "signatures_enabled",
    "old_slow_mode",
    "new_slow_mode",
)


class ChatEvent(Object):
    """One entry of a supergroup's or channel's admin log.

    Yielded by :meth:`Client.get_chat_event_log`. ``action`` says what
    happened; only the fields that action sets are filled, and every other
    field is ``None``.

    Attributes:
        id (int): The event's id.
        date (datetime): When the event happened.
        user (User): The administrator (or member) who did it.
        action (ChatEventAction): What happened. An action oxigram has no
            :class:`~oxigram.enums.ChatEventAction` value for is a string
            instead, starting with ``"ChatEventAction.UNKNOWN-"`` and naming
            the raw action type, as Pyrogram writes it.
        old_description (str): The previous description
            (``DESCRIPTION_CHANGED``).
        new_description (str): The new description (``DESCRIPTION_CHANGED``).
        old_history_ttl (int): The previous auto-delete timer, in seconds
            (``HISTORY_TTL_CHANGED``).
        new_history_ttl (int): The new auto-delete timer, in seconds
            (``HISTORY_TTL_CHANGED``).
        old_title (str): The previous title (``TITLE_CHANGED``).
        new_title (str): The new title (``TITLE_CHANGED``).
        old_username (str): The previous username (``USERNAME_CHANGED``).
        new_username (str): The new username (``USERNAME_CHANGED``).
        invites_enabled (bool): Whether members may now invite users
            (``INVITES_ENABLED``).
        history_hidden (bool): Whether the history is now hidden from new
            members (``HISTORY_HIDDEN``).
        signatures_enabled (bool): Whether channel posts are now signed
            (``SIGNATURES_ENABLED``).
        old_slow_mode (int): The previous slow mode delay, in seconds
            (``SLOW_MODE_CHANGED``).
        new_slow_mode (int): The new slow mode delay, in seconds
            (``SLOW_MODE_CHANGED``).
        deleted_message (oxigram.types.Message): The deleted message
            (``MESSAGE_DELETED``).
        old_message (oxigram.types.Message): The message before the edit
            (``MESSAGE_EDITED``).
        new_message (oxigram.types.Message): The message after the edit
            (``MESSAGE_EDITED``).
        stopped_poll (oxigram.types.Message): The message of the stopped poll
            (``POLL_STOPPED``).
        pinned_message (oxigram.types.Message): The pinned message
            (``MESSAGE_PINNED``).
        unpinned_message (oxigram.types.Message): The unpinned message
            (``MESSAGE_UNPINNED``).
        invited_member (oxigram.types.ChatMember): The member who was added
            (``MEMBER_INVITED``).
        old_administrator_privileges (oxigram.types.ChatMember): The member
            before their administrator rights changed
            (``ADMINISTRATOR_PRIVILEGES_CHANGED``).
        new_administrator_privileges (oxigram.types.ChatMember): The member
            after their administrator rights changed
            (``ADMINISTRATOR_PRIVILEGES_CHANGED``).
        old_member_permissions (oxigram.types.ChatMember): The member before
            they were banned, restricted or freed
            (``MEMBER_PERMISSIONS_CHANGED``).
        new_member_permissions (oxigram.types.ChatMember): The member after
            they were banned, restricted or freed
            (``MEMBER_PERMISSIONS_CHANGED``).
        old_invite_link (oxigram.types.ChatInviteLink): The invite link
            before the edit (``INVITE_LINK_EDITED``).
        new_invite_link (oxigram.types.ChatInviteLink): The invite link after
            the edit (``INVITE_LINK_EDITED``).
        revoked_invite_link (oxigram.types.ChatInviteLink): The revoked
            invite link (``INVITE_LINK_REVOKED``).
        deleted_invite_link (oxigram.types.ChatInviteLink): The deleted
            invite link (``INVITE_LINK_DELETED``).
        old_linked_chat (oxigram.types.Chat): The previous linked chat
            (``LINKED_CHAT_CHANGED``).
        new_linked_chat (oxigram.types.Chat): The new linked chat
            (``LINKED_CHAT_CHANGED``).
        old_photo (oxigram.types.Photo): The previous chat photo
            (``PHOTO_CHANGED``). ``None`` when there was none.
        new_photo (oxigram.types.Photo): The new chat photo
            (``PHOTO_CHANGED``). ``None`` when it was removed.
        old_chat_permissions (oxigram.types.ChatPermissions): The members'
            default rights before the change (``CHAT_PERMISSIONS_CHANGED``).
        new_chat_permissions (oxigram.types.ChatPermissions): The members'
            default rights after the change (``CHAT_PERMISSIONS_CHANGED``).
    """

    id: int
    date: datetime | None
    user: User | None
    action: ChatEventAction | str

    @classmethod
    async def _parse(cls, client: Client, data: dict[str, Any]) -> ChatEvent:
        from .chat import Chat, ChatPermissions
        from .chat_member import ChatMember
        from .invite_link import ChatInviteLink
        from .message import Message
        from .photo import Photo
        from .user import User

        self = cls()
        self.id = data["id"]
        self.date = timestamp_to_datetime(data.get("date"))
        self.user = User._parse(client, data.get("user"))
        action = data.get("action") or "unknown"
        self.action = (
            f"ChatEventAction.UNKNOWN-types.{_pascal(data.get('raw_action') or '')}"
            if action == "unknown"
            else ChatEventAction(action)
        )

        def value(key: str) -> Any:
            return data.get(key)

        for key in _PLAIN:
            setattr(self, key, value(key))
        for key in _MESSAGES:
            setattr(self, key, await Message._parse(client, value(key)) if value(key) else None)
        for key in _MEMBERS:
            setattr(self, key, ChatMember._from_dict(value(key), client) if value(key) else None)
        for key in _LINKS:
            setattr(self, key, ChatInviteLink(**value(key)) if value(key) else None)
        for key in _CHATS:
            chat = Chat._from_dict(value(key))
            setattr(self, key, chat._bind(client) if chat else None)
        for key in _PHOTOS:
            setattr(self, key, Photo._from_dict(value(key)))
        for key in _PERMISSIONS:
            setattr(self, key, ChatPermissions._from_dict(value(key)))
        return self

    def __repr__(self) -> str:
        return f"ChatEvent(id={self.id!r}, action={self.action!r})"


def _pascal(name: str) -> str:
    """A TL name's class name (``channelAdminLogEventActionX`` →
    ``ChannelAdminLogEventActionX``)."""
    return name[:1].upper() + name[1:]


class ChatEventFilter(Object):
    """Which kinds of admin log events :meth:`Client.get_chat_event_log` lists.

    Turn on the kinds you want; with none turned on, every kind is listed.

    Attributes:
        new_restrictions (bool): Bans, unbans, restrictions and their
            removal.
        new_privileges (bool): Promotions and demotions of administrators.
        new_members (bool): Members joining or being added.
        chat_info (bool): Changes to the chat's information, such as its
            title, description or photo.
        chat_settings (bool): Changes to the chat's settings.
        invite_links (bool): Invite links being created, edited, revoked or
            deleted.
        deleted_messages (bool): Deleted messages.
        edited_messages (bool): Edited messages.
        pinned_messages (bool): Pinned and unpinned messages.
        leaving_members (bool): Members leaving.
        video_chats (bool): Video chat events.

    Example:
        ```python
        from oxigram.types import ChatEventFilter

        joins = ChatEventFilter(new_members=True)
        async for event in app.get_chat_event_log(chat_id, filters=joins):
            print(event.user.first_name, event.action)
        ```
    """

    def __init__(
        self,
        *,
        new_restrictions: bool = False,
        new_privileges: bool = False,
        new_members: bool = False,
        chat_info: bool = False,
        chat_settings: bool = False,
        invite_links: bool = False,
        deleted_messages: bool = False,
        edited_messages: bool = False,
        pinned_messages: bool = False,
        leaving_members: bool = False,
        video_chats: bool = False,
    ) -> None:
        self.new_restrictions = new_restrictions
        self.new_privileges = new_privileges
        self.new_members = new_members
        self.chat_info = chat_info
        self.chat_settings = chat_settings
        self.invite_links = invite_links
        self.deleted_messages = deleted_messages
        self.edited_messages = edited_messages
        self.pinned_messages = pinned_messages
        self.leaving_members = leaving_members
        self.video_chats = video_chats

    def _to_dict(self) -> dict[str, bool]:
        """The wire filter's event kinds."""
        restrictions = self.new_restrictions
        return {
            "ban": restrictions,
            "unban": restrictions,
            "kick": restrictions,
            "unkick": restrictions,
            "promote": self.new_privileges,
            "demote": self.new_privileges,
            "join": self.new_members,
            "invite": self.new_members,
            "info": self.chat_info,
            "settings": self.chat_settings,
            "invites": self.invite_links,
            "delete": self.deleted_messages,
            "edit": self.edited_messages,
            "pinned": self.pinned_messages,
            "leave": self.leaving_members,
            "group_call": self.video_chats,
        }
