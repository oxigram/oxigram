from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ..enums import ChatMembersFilter, ChatType
from ._from_dict import FromDict
from .profile import ChatPhoto
from .profile import restrictions as _restrictions
from .service import ChatReactions

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterable
    from datetime import datetime

    from ..client import Client
    from .chat_member import ChatMember
    from .message import Message
    from .profile import Restriction


class Chat(FromDict):
    """A chat (private conversation, basic group, supergroup or channel).

    Instances coming from updates are bound to the receiving client, so the
    bound methods (``get_member``, ``ban_member``, …) work. The full-chat
    fields (``bio``, ``description``, ``members_count``, ``invite_link``, …)
    are only set by :meth:`~pyrogram.Client.get_chat`.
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
        distance: int | None = None,
        is_verified: bool | None = None,
        is_restricted: bool | None = None,
        is_creator: bool | None = None,
        is_scam: bool | None = None,
        is_fake: bool | None = None,
        is_support: bool | None = None,
        photo: dict[str, Any] | ChatPhoto | None = None,
        restrictions: list[dict[str, Any]] | list[Restriction] | None = None,
        permissions: dict[str, Any] | ChatPermissions | None = None,
        available_reactions: Any | None = None,
        send_as_chat: Chat | None = None,
        is_forum: bool | None = None,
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
        self.linked_chat: Chat | None = (
            Chat._from_dict(linked_chat) if isinstance(linked_chat, dict) else linked_chat
        )
        self.pinned_message: Message | None = pinned_message
        self.distance = distance
        self.is_verified = is_verified
        self.is_restricted = is_restricted
        self.is_creator = is_creator
        self.is_scam = is_scam
        self.is_fake = is_fake
        self.is_support = is_support
        self.photo = ChatPhoto(**photo) if isinstance(photo, dict) else photo
        self.restrictions: list[Restriction] | None = (
            _restrictions(restrictions) if restrictions else None
        )
        self.permissions: ChatPermissions | None = (
            ChatPermissions._from_dict(permissions)
            if isinstance(permissions, dict)
            else permissions
        )
        self.available_reactions: ChatReactions | None = (
            ChatReactions._from_dict(available_reactions)
            if isinstance(available_reactions, dict)
            else available_reactions
        )
        self.send_as_chat = send_as_chat
        # Past Pyrogram 2.0.106: True for forums, None otherwise.
        self.is_forum = is_forum
        self._client: Client | None = None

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

    async def ban_member(
        self, user_id: int | str, until_date: datetime | None = None
    ) -> Message | bool:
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
    ) -> Chat:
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

    async def add_members(
        self, user_ids: int | str | Iterable[int | str], forward_limit: int = 100
    ) -> bool:
        """Add one user or several to this chat."""
        return await self._bound_client().add_chat_members(
            self._bound_id(), user_ids, forward_limit
        )

    async def join(self) -> Chat:
        """Join this chat (by username when it has one)."""
        return await self._bound_client().join_chat(self.username or self._bound_id())

    async def leave(self) -> bool:
        """Leave this chat."""
        return await self._bound_client().leave_chat(self._bound_id())

    async def archive(self) -> bool:
        """Move this chat to the archive."""
        return await self._bound_client().archive_chats(self._bound_id())

    async def unarchive(self) -> bool:
        """Move this chat out of the archive."""
        return await self._bound_client().unarchive_chats(self._bound_id())

    async def mark_unread(self) -> bool:
        """Mark this chat as unread."""
        return await self._bound_client().mark_chat_unread(self._bound_id())

    async def set_title(self, title: str) -> bool:
        """Rename this chat."""
        return await self._bound_client().set_chat_title(self._bound_id(), title)

    async def set_description(self, description: str) -> bool:
        """Change this chat's description."""
        return await self._bound_client().set_chat_description(self._bound_id(), description)

    async def set_photo(
        self, *, photo: Any = None, video: Any = None, video_start_ts: float | None = None
    ) -> bool:
        """Change this chat's photo (see :meth:`Client.set_chat_photo`)."""
        return await self._bound_client().set_chat_photo(
            self._bound_id(), photo=photo, video=video, video_start_ts=video_start_ts
        )

    async def set_protected_content(self, enabled: bool) -> bool:
        """Turn content protection of this chat on or off."""
        return await self._bound_client().set_chat_protected_content(self._bound_id(), enabled)

    async def export_invite_link(self) -> str:
        """Renew this chat's primary invite link and return the new one."""
        return await self._bound_client().export_chat_invite_link(self._bound_id())

    async def unpin_all_messages(self) -> bool:
        """Unpin every pinned message of this chat."""
        return await self._bound_client().unpin_all_chat_messages(self._bound_id())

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


class ChatPrivileges(FromDict):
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
        *,
        can_manage_topics: bool = False,
        can_post_stories: bool = False,
        can_edit_stories: bool = False,
        can_delete_stories: bool = False,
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
        # past Pyrogram 2.0.106
        self.can_manage_topics = can_manage_topics
        self.can_post_stories = can_post_stories
        self.can_edit_stories = can_edit_stories
        self.can_delete_stories = can_delete_stories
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
                "can_manage_topics",
                "can_post_stories",
                "can_edit_stories",
                "can_delete_stories",
            )
        }

    def __repr__(self) -> str:
        granted = [k for k, v in self._to_dict().items() if v]
        return f"ChatPrivileges({', '.join(granted)})"


class ChatPermissions(FromDict):
    """What a member is allowed to do in a chat. A right left out (None) is
    not granted: ``ChatPermissions()`` mutes.

    Past Pyrogram 2.0.106, the keyword-only media kinds grant media one by
    one (``can_send_photos``, ``can_send_videos``, ``can_send_video_notes``,
    ``can_send_audios``, ``can_send_voice_notes``, ``can_send_documents``);
    a kind left out follows ``can_send_media_messages``. ``can_manage_topics``
    lets members create forum topics; left out, it stays as it was."""

    def __init__(
        self,
        can_send_messages: bool | None = None,
        can_send_media_messages: bool | None = None,
        can_send_other_messages: bool | None = None,
        can_send_polls: bool | None = None,
        can_add_web_page_previews: bool | None = None,
        can_change_info: bool | None = None,
        can_invite_users: bool | None = None,
        can_pin_messages: bool | None = None,
        *,
        can_send_photos: bool | None = None,
        can_send_videos: bool | None = None,
        can_send_video_notes: bool | None = None,
        can_send_audios: bool | None = None,
        can_send_voice_notes: bool | None = None,
        can_send_documents: bool | None = None,
        can_manage_topics: bool | None = None,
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
        self.can_send_photos = can_send_photos
        self.can_send_videos = can_send_videos
        self.can_send_video_notes = can_send_video_notes
        self.can_send_audios = can_send_audios
        self.can_send_voice_notes = can_send_voice_notes
        self.can_send_documents = can_send_documents
        self.can_manage_topics = can_manage_topics
        self.__dict__.update(_extra)

    # rights past Pyrogram 2.0.106; None (left out) travels as nothing
    _NEW_RIGHTS = (
        "can_send_photos",
        "can_send_videos",
        "can_send_video_notes",
        "can_send_audios",
        "can_send_voice_notes",
        "can_send_documents",
        "can_manage_topics",
    )

    _RIGHTS = (
        "can_send_messages",
        "can_send_media_messages",
        "can_send_other_messages",
        "can_send_polls",
        "can_add_web_page_previews",
        "can_change_info",
        "can_invite_users",
        "can_pin_messages",
    )

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> ChatPermissions | None:
        """Telegram's rights for a chat or member: every right is a bool
        (the core leaves out the ones not granted)."""
        if data is None:
            return None
        return cls(**{**dict.fromkeys(cls._RIGHTS, False), **data})

    def _to_dict(self) -> dict[str, bool]:
        rights = {k: bool(getattr(self, k)) for k in self._RIGHTS}
        for key in self._NEW_RIGHTS:
            value = getattr(self, key, None)
            if value is not None:
                rights[key] = bool(value)
        return rights

    def __repr__(self) -> str:
        granted = [k for k, v in self._to_dict().items() if v]
        return f"ChatPermissions({', '.join(granted)})"
