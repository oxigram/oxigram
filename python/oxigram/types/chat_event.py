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
    """One entry of a supergroup's or channel's admin log: who did what
    (``action``), with the old and new values that action changed. Fields
    other actions set are ``None``."""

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
            setattr(self, key, ChatMember._from_dict(value(key)) if value(key) else None)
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
    """Which kinds of admin log events :meth:`Client.get_chat_event_log`
    lists (none set: all of them)."""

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
