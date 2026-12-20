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
    """A topic of a forum supergroup.

    Returned by :meth:`Client.get_forum_topics` and
    :meth:`Client.get_forum_topics_by_id`. A deleted topic keeps only
    ``message_thread_id`` and ``is_deleted``; its other fields are ``None``.

    Attributes:
        message_thread_id (int): The topic's id: the id of its first message,
            and what the send methods' ``message_thread_id`` takes to post
            into it. The General topic's is ``1``.
        name (str): The topic's name.
        icon_color (int): The color of the topic's icon, as an RGB integer.
        icon_custom_emoji_id (int): The custom emoji shown as the topic's
            icon, if any.
        date (datetime): When the topic was created.
        creator (User): The user who created the topic.
        creator_chat (Chat): The chat that created the topic, when it was
            created on behalf of a chat rather than by a user.
        is_general (bool): Whether this is the General topic.
        is_closed (bool): Whether the topic is closed to new messages.
        is_pinned (bool): Whether the topic is pinned.
        is_hidden (bool): Whether the topic (the General one) is hidden.
        is_my (bool): Whether the account created the topic.
        is_deleted (bool): Whether the topic was deleted.
        top_message (Message): The topic's last message.
        unread_count (int): How many messages in the topic are unread.
        unread_mentions_count (int): How many unread messages in the topic
            mention the account.
        unread_reactions_count (int): How many unread reactions there are to
            the account's messages in the topic.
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
    """A service message's details of a forum topic being created.

    Found in ``Message.forum_topic_created``.

    Attributes:
        name (str): The new topic's name.
        icon_color (int): The color of the topic's icon, as an RGB integer.
        icon_custom_emoji_id (int): The custom emoji shown as the topic's
            icon, if any.
    """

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
    """A service message's details of a forum topic being renamed or given a new icon.

    Found in ``Message.forum_topic_edited``. The fields that didn't change
    are ``None``.

    Attributes:
        name (str): The topic's new name.
        icon_custom_emoji_id (int): The custom emoji now shown as the topic's
            icon.
    """

    def __init__(self, *, name: str | None = None, icon_custom_emoji_id: int | None = None) -> None:
        self.name = name
        self.icon_custom_emoji_id = icon_custom_emoji_id


class ForumTopicClosed(Object):
    """A service message's marker of a forum topic being closed.

    Found in ``Message.forum_topic_closed``.
    """


class ForumTopicReopened(Object):
    """A service message's marker of a forum topic being reopened.

    Found in ``Message.forum_topic_reopened``.
    """


class GeneralForumTopicHidden(Object):
    """A service message's marker of the General topic being hidden.

    Found in ``Message.general_forum_topic_hidden``.
    """


class GeneralForumTopicUnhidden(Object):
    """A service message's marker of the General topic being unhidden.

    Found in ``Message.general_forum_topic_unhidden``.
    """


# The service-message fields these fill, by the schema key the core sends.
TOPIC_SERVICE_TYPES: dict[str, type[Object]] = {
    "forum_topic_created": ForumTopicCreated,
    "forum_topic_edited": ForumTopicEdited,
    "forum_topic_closed": ForumTopicClosed,
    "forum_topic_reopened": ForumTopicReopened,
    "general_forum_topic_hidden": GeneralForumTopicHidden,
    "general_forum_topic_unhidden": GeneralForumTopicUnhidden,
}
