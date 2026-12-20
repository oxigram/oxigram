"""Saved Messages, past Pyrogram 2.0.106: `SavedDialog`, a chat saved
messages came from, and `SavedReactionTag`, a reaction that labels saved
messages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .chat import Chat
from .message import Message
from .object import Object
from .service import Reaction

if TYPE_CHECKING:
    from ..client import Client


class SavedDialog(Object):
    """A chat messages in Saved Messages were forwarded from, as
    :meth:`Client.get_saved_dialogs` yields it. Messages you saved yourself
    count under your own chat.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        chat (Chat): The chat the saved messages came from.
        top_message (Message): The newest message saved from it. ``None``
            when Telegram reports none.
        is_pinned (bool): Whether the chat is pinned in Saved Messages.
    """

    def __init__(
        self,
        *,
        chat: Chat | None = None,
        top_message: Message | None = None,
        is_pinned: bool = False,
    ) -> None:
        self.chat = chat
        self.top_message = top_message
        self.is_pinned = is_pinned

    @classmethod
    async def _parse(cls, client: Client | None, data: dict[str, Any]) -> SavedDialog:
        chat = Chat._from_dict(data.get("chat"))
        if chat is not None and client is not None:
            chat._bind(client)
        top = data.get("top_message")
        return cls(
            chat=chat,
            top_message=(
                await Message._parse(client, top, replies=0) if isinstance(top, dict) else None
            ),
            is_pinned=bool(data.get("is_pinned")),
        )


class SavedReactionTag(Object):
    """A reaction that labels messages in Saved Messages (a Telegram Premium
    feature), as :meth:`Client.get_saved_reaction_tags` returns it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        reaction (Reaction): The reaction: an emoji or a custom emoji.
        title (str): The tag's name. ``None`` when it has none.
        count (int): How many saved messages carry the tag.
    """

    def __init__(self, *, reaction: Reaction, title: str | None = None, count: int = 0) -> None:
        self.reaction = reaction
        self.title = title
        self.count = count

    @classmethod
    def _parse(cls, data: dict[str, Any]) -> SavedReactionTag:
        return cls(
            reaction=Reaction(**data["reaction"]),
            title=data.get("title"),
            count=data.get("count") or 0,
        )
