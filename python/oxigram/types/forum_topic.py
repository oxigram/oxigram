"""Forum topics and the service messages that create and change them."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..utils import timestamp_to_datetime
from .object import Object

if TYPE_CHECKING:
    from ..client import Client
    from .chat import Chat
    from .message import Message
    from .user import User


class ForumTopic(Object):
    """A topic of a forum.

    ``message_thread_id`` is the topic's id: the id of its first message,
    and what sends take to post into it. The General topic is
    ``message_thread_id`` 1. A deleted topic keeps only its id and
    ``is_deleted``.
    """

    def __init__(
        self,
        *,
        message_thread_id: int,
        name: str | None = None,
        icon_color: int | None = None,
        icon_custom_emoji_id: int | None = None,
        date: datetime | None = None,
        creator: User | None = None,
        creator_chat: Chat | None = None,
        is_general: bool | None = None,
        is_closed: bool | None = None,
        is_pinned: bool | None = None,
        is_hidden: bool | None = None,
        is_my: bool | None = None,
        is_deleted: bool | None = None,
        top_message: Message | None = None,
        unread_count: int | None = None,
        unread_mentions_count: int | None = None,
        unread_reactions_count: int | None = None,
    ) -> None:
        self.message_thread_id = message_thread_id
        self.name = name
        self.icon_color = icon_color
        self.icon_custom_emoji_id = icon_custom_emoji_id
        self.date = date
        self.creator = creator
        self.creator_chat = creator_chat
        self.is_general = is_general
        self.is_closed = is_closed
        self.is_pinned = is_pinned
        self.is_hidden = is_hidden
        self.is_my = is_my
        self.is_deleted = is_deleted
        self.top_message = top_message
        self.unread_count = unread_count
        self.unread_mentions_count = unread_mentions_count
        self.unread_reactions_count = unread_reactions_count

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ForumTopic:
        from .chat import Chat
        from .message import Message
        from .user import User

        creator_chat = Chat._from_dict(data.get("creator_chat"))
        if creator_chat is not None and client is not None:
            creator_chat._bind(client)
        top_message = data.get("top_message")
        return cls(
            message_thread_id=data["message_thread_id"],
            name=data.get("name"),
            icon_color=data.get("icon_color"),
            icon_custom_emoji_id=data.get("icon_custom_emoji_id"),
            date=timestamp_to_datetime(data.get("date")),
            creator=User._parse(client, data.get("creator")),
            creator_chat=creator_chat,
            is_general=data.get("is_general"),
            is_closed=data.get("is_closed"),
            is_pinned=data.get("is_pinned"),
            is_hidden=data.get("is_hidden"),
            is_my=data.get("is_my"),
            is_deleted=data.get("is_deleted"),
            top_message=Message._from_dict(client, top_message) if top_message else None,
            unread_count=data.get("unread_count"),
            unread_mentions_count=data.get("unread_mentions_count"),
            unread_reactions_count=data.get("unread_reactions_count"),
        )


class ForumTopicCreated(Object):
    """A forum topic was created (``Message.forum_topic_created``)."""

    def __init__(
        self,
        *,
        name: str,
        icon_color: int | None = None,
        icon_custom_emoji_id: int | None = None,
    ) -> None:
        self.name = name
        self.icon_color = icon_color
        self.icon_custom_emoji_id = icon_custom_emoji_id


class ForumTopicEdited(Object):
    """A forum topic was renamed or got a new icon; the fields that did not
    change are None (``Message.forum_topic_edited``)."""

    def __init__(self, *, name: str | None = None, icon_custom_emoji_id: int | None = None) -> None:
        self.name = name
        self.icon_custom_emoji_id = icon_custom_emoji_id


class ForumTopicClosed(Object):
    """A forum topic was closed (``Message.forum_topic_closed``)."""


class ForumTopicReopened(Object):
    """A forum topic was reopened (``Message.forum_topic_reopened``)."""


class GeneralForumTopicHidden(Object):
    """The General topic was hidden (``Message.general_forum_topic_hidden``)."""


class GeneralForumTopicUnhidden(Object):
    """The General topic was unhidden (``Message.general_forum_topic_unhidden``)."""


# The service-message fields these fill, by the schema key the core sends.
TOPIC_SERVICE_TYPES: dict[str, type[Object]] = {
    "forum_topic_created": ForumTopicCreated,
    "forum_topic_edited": ForumTopicEdited,
    "forum_topic_closed": ForumTopicClosed,
    "forum_topic_reopened": ForumTopicReopened,
    "general_forum_topic_hidden": GeneralForumTopicHidden,
    "general_forum_topic_unhidden": GeneralForumTopicUnhidden,
}
