"""``ChatPreview``: a chat seen through its invite link."""

from __future__ import annotations

from typing import Any

from ..enums import ChatType
from .object import Object
from .photo import Photo
from .user import User


class ChatPreview(Object):
    """What an invite link shows of a chat the account hasn't joined.

    :meth:`Client.get_chat` returns one when given the invite link of such
    a chat.

    Attributes:
        title (str): The chat's title.
        type (ChatType): What kind of chat it is.
        members_count (int): How many members the chat has.
        photo (Photo): The chat's photo, if it has one.
        members (list[User]): Some of the chat's members, as the preview
            shows them. ``None`` when there are none to show.
    """

    def __init__(
        self,
        *,
        title: str,
        type: str | ChatType,
        members_count: int,
        photo: dict[str, Any] | Photo | None = None,
        members: list[dict[str, Any]] | list[User] | None = None,
    ) -> None:
        self.title = title
        self.type = ChatType(type)
        self.members_count = members_count
        self.photo = Photo._from_dict(photo) if isinstance(photo, dict) else photo
        self.members = (
            [User(**m) if isinstance(m, dict) else m for m in members] if members else None
        )
