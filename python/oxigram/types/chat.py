from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import ChatMembersFilter, ChatType

if TYPE_CHECKING:
    from collections.abc import AsyncIterator
    from datetime import datetime

    from ..client import Client
    from .chat_member import ChatMember
    from .message import Message


class Chat:
    """A chat (private conversation, basic group, supergroup or channel).

    Instances coming from updates are bound to the receiving client, so
    Pyrogram's bound methods (``get_member``, ``ban_member``, …) work.
    The full-chat fields (``bio``, ``description``, ``members_count``,
    ``invite_link``, …) are only set by :meth:`~pyrogram.Client.get_chat`,
    exactly the Pyrogram contract.
    """

    def __init__(
        self,
        id: int | None = None,
        type: str | None = None,
        title: str | None = None,
        username: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        dc_id: int | None = None,
        bio: str | None = None,
        description: str | None = None,
        members_count: int | None = None,
        invite_link: str | None = None,
        has_protected_content: bool | None = None,
        sticker_set_name: str | None = None,
        can_set_sticker_set: bool | None = None,
        linked_chat: Chat | dict[str, Any] | None = None,
        pinned_message: Message | None = None,
        **_extra: Any,
    ) -> None:
        self.id = id
        self.type: ChatType | None = ChatType(type) if type is not None else None
        self.title = title
        self.username = username
        self.first_name = first_name
        self.last_name = last_name
        self.dc_id = dc_id
        self.bio = bio
        self.description = description
        self.members_count = members_count
        self.invite_link = invite_link
        self.has_protected_content = has_protected_content
        self.sticker_set_name = sticker_set_name
        self.can_set_sticker_set = can_set_sticker_set
        # the core's JSON carries the linked chat as its nested dict
        self.linked_chat: Chat | None = (
            Chat._from_dict(linked_chat) if isinstance(linked_chat, dict) else linked_chat
        )
        self.pinned_message: Message | None = pinned_message
        self._client: Client | None = None

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Chat | None:
        if data is None:
            return None
        return cls(**data)

    # -- client binding ------------------------------------------------------

    def _bind(self, client: Client) -> Chat:
        self._client = client
        return self

    def _bound_client(self) -> Client:
        if self._client is None:
            raise ConnectionError("this Chat is not bound to a client")
        return self._client

    def _bound_id(self) -> int:
        if self.id is None:
            raise ValueError("this chat has no id")
        return self.id

    # -- bound methods (Pyrogram subset) --------------------------------------

    async def get_member(self, user_id: int) -> ChatMember:
        """Get information about one member of this chat."""
        return await self._bound_client().get_chat_member(self._bound_id(), user_id)

    def get_members(
        self,
        query: str = "",
        limit: int = 0,
        filter: ChatMembersFilter = ChatMembersFilter.SEARCH,
    ) -> AsyncIterator[ChatMember]:
        """Iterate over the members of this chat; see :meth:`Client.get_chat_members`."""
        return self._bound_client().get_chat_members(self._bound_id(), query, limit, filter)

    async def get_members_count(self) -> int:
        """The number of members in this chat."""
        return await self._bound_client().get_chat_members_count(self._bound_id())

    async def ban_member(self, user_id: int | str, until_date: datetime | None = None) -> bool:
        """Ban (and kick) a member from this chat."""
        return await self._bound_client().ban_chat_member(self._bound_id(), user_id, until_date)

    async def unban_member(self, user_id: int) -> bool:
        """Unban a member of this chat."""
        return await self._bound_client().unban_chat_member(self._bound_id(), user_id)

    async def restrict_member(
        self,
        user_id: int | str,
        permissions: ChatPermissions,
        until_date: datetime | None = None,
    ) -> bool:
        """Restrict what a member of this chat can do."""
        return await self._bound_client().restrict_chat_member(
            self._bound_id(), user_id, permissions, until_date
        )

    async def promote_member(
        self,
        user_id: int | str,
        privileges: ChatPrivileges | None = None,
    ) -> bool:
        """Promote (or demote, with all-false privileges) a member."""
        return await self._bound_client().promote_chat_member(self._bound_id(), user_id, privileges)

    # -- misc -------------------------------------------------------------------

    @property
    def name(self) -> str:
        if self.type in (ChatType.PRIVATE, ChatType.BOT):
            if not self.first_name:
                return self.last_name or ""
            if self.last_name:
                return f"{self.first_name} {self.last_name}"
            return self.first_name
        return self.title or ""

    def json(self) -> dict[str, Any]:
        """This chat as a plain dict."""
        out: dict[str, Any] = {
            "id": self.id,
            "type": self.type.value if self.type else None,
            "title": self.title,
            "username": self.username,
        }
        if self.dc_id is not None:
            out["dc_id"] = self.dc_id
        return out

    def __repr__(self) -> str:
        return f"Chat(id={self.id!r}, type={self.type!r}, title={self.title!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Chat) and self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)


class ChatPrivileges:
    """What an administrator is allowed to do (Pyrogram-compatible dataclass)."""

    def __init__(
        self,
        can_manage_chat: bool = True,
        can_delete_messages: bool = False,
        can_manage_video_chats: bool = False,
        can_restrict_members: bool = False,
        can_promote_members: bool = False,
        can_change_info: bool = False,
        can_invite_users: bool = False,
        can_post_messages: bool = False,
        can_edit_messages: bool = False,
        can_pin_messages: bool = False,
        is_anonymous: bool = False,
        **_extra: Any,
    ) -> None:
        self.can_manage_chat = can_manage_chat
        self.can_delete_messages = can_delete_messages
        self.can_manage_video_chats = can_manage_video_chats
        self.can_restrict_members = can_restrict_members
        self.can_promote_members = can_promote_members
        self.can_change_info = can_change_info
        self.can_invite_users = can_invite_users
        self.can_post_messages = can_post_messages
        self.can_edit_messages = can_edit_messages
        self.can_pin_messages = can_pin_messages
        self.is_anonymous = is_anonymous
        self.__dict__.update(_extra)

    def _to_dict(self) -> dict[str, bool]:
        return {
            k: bool(getattr(self, k))
            for k in (
                "can_manage_chat",
                "can_delete_messages",
                "can_manage_video_chats",
                "can_restrict_members",
                "can_promote_members",
                "can_change_info",
                "can_invite_users",
                "can_post_messages",
                "can_edit_messages",
                "can_pin_messages",
                "is_anonymous",
            )
        }

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> ChatPrivileges | None:
        if data is None:
            return None
        return cls(**data)

    def __repr__(self) -> str:
        granted = [k for k, v in self._to_dict().items() if v]
        return f"ChatPrivileges({', '.join(granted)})"


class ChatPermissions:
    """What a member is allowed to do in a chat (all False == fully muted)."""

    def __init__(
        self,
        can_send_messages: bool = False,
        can_send_media_messages: bool = False,
        can_send_other_messages: bool = False,
        can_send_polls: bool = False,
        can_add_web_page_previews: bool = False,
        can_change_info: bool = False,
        can_invite_users: bool = False,
        can_pin_messages: bool = False,
        **_extra: Any,
    ) -> None:
        self.can_send_messages = can_send_messages
        self.can_send_media_messages = can_send_media_messages
        self.can_send_other_messages = can_send_other_messages
        self.can_send_polls = can_send_polls
        self.can_add_web_page_previews = can_add_web_page_previews
        self.can_change_info = can_change_info
        self.can_invite_users = can_invite_users
        self.can_pin_messages = can_pin_messages
        self.__dict__.update(_extra)

    def _to_dict(self) -> dict[str, bool]:
        return {
            k: bool(getattr(self, k))
            for k in (
                "can_send_messages",
                "can_send_media_messages",
                "can_send_other_messages",
                "can_send_polls",
                "can_add_web_page_previews",
                "can_change_info",
                "can_invite_users",
                "can_pin_messages",
            )
        }

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> ChatPermissions | None:
        if data is None:
            return None
        return cls(**data)

    def __repr__(self) -> str:
        granted = [k for k, v in self._to_dict().items() if v]
        return f"ChatPermissions({', '.join(granted)})"
