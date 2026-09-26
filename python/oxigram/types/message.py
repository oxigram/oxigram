from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, Optional

from ..enums import ChatType
from ..errors import ContinuePropagation, StopPropagation
from .chat import Chat
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client


class Message(Update):
    """A message (Pyrogram-compatible subset, see DESIGN.md §4.3).

    Instances are built from the native schema dicts; bound methods hold a
    reference to the owning client, exactly like Pyrogram does.
    """

    def __init__(self, **kwargs: Any) -> None:
        # Every Pyrogram-visible field defaults to None so bots can do
        # `if message.photo:` style checks on data this PoC doesn't parse yet.
        self._client: Optional[Client] = None
        self.id: Optional[int] = None
        self.text: Optional[str] = None
        self.caption: Optional[str] = None
        self.date: Optional[datetime] = None
        self.outgoing: bool = False
        self.service: bool = False
        self.chat: Optional[Chat] = None
        self.from_user: Optional[User] = None
        self.sender_chat: Optional[Chat] = None
        self.reply_to_message_id: Optional[int] = None
        self.reply_to_message: Optional[Message] = None
        self.media: Optional[Any] = None
        self.reply_markup: Optional[Any] = None
        self.entities: Optional[Any] = None
        self.mentioned: Optional[bool] = None
        self.via_bot: Optional[User] = None
        self.forward_date: Optional[int] = None
        self.forward_from: Optional[User] = None
        self.forward_from_chat: Optional[Chat] = None
        self.new_chat_members: Optional[Any] = None
        self.left_chat_member: Optional[User] = None
        self.new_chat_title: Optional[str] = None
        self.new_chat_photo: Optional[Any] = None
        self.delete_chat_photo: Optional[bool] = None
        self.group_chat_created: Optional[bool] = None
        self.supergroup_chat_created: Optional[bool] = None
        self.channel_chat_created: Optional[bool] = None
        self.migrate_to_chat_id: Optional[int] = None
        self.migrate_from_chat_id: Optional[int] = None
        self.pinned_message: Optional[Message] = None
        self.game_high_score: Optional[int] = None
        self.video_chat_started: Optional[bool] = None
        self.video_chat_ended: Optional[bool] = None
        self.video_chat_members_invited: Optional[Any] = None
        self.media_group_id: Optional[int] = None
        self.has_media_spoiler: Optional[bool] = None
        self.scheduled: Optional[bool] = None
        self.from_scheduled: Optional[bool] = None
        self.command: Optional[Any] = None
        self.matches: Optional[Any] = None
        self.__dict__.update(kwargs)

    # -- construction ---------------------------------------------------------

    @classmethod
    def _from_dict(cls, client: Optional[Client], data: Dict[str, Any]) -> Message:
        self = cls()
        self._client = client
        self.id = data.get("id")
        self.text = data.get("text")
        self.caption = data.get("caption")
        self.date = (
            datetime.fromtimestamp(data["date"]) if data.get("date") else None
        )
        self.outgoing = bool(data.get("outgoing"))
        self.service = bool(data.get("service"))
        self.chat = Chat._from_dict(data.get("chat"))
        self.from_user = User._from_dict(data.get("from_user"))
        self.sender_chat = Chat._from_dict(data.get("sender_chat"))
        self.reply_to_message_id = data.get("reply_to_message_id")
        self.media = data.get("media") or None
        # Same routing rule as the Rust converter: a media message's raw text
        # is its caption (defense in depth for hand-built dicts).
        if self.media and self.text and self.caption is None:
            self.caption = self.text
            self.text = None
        self.command = None
        self.matches = None
        return self

    # -- properties -----------------------------------------------------------

    @property
    def incoming(self) -> bool:
        return not self.outgoing

    @property
    def client(self) -> Client:
        """The client this message is bound to (set by the dispatcher)."""
        if self._client is None:
            raise ConnectionError(
                "this Message is not bound to a client; it was likely built "
                "manually instead of received"
            )
        return self._client

    @property
    def _chat_id(self) -> Optional[int]:
        return self.chat.id if self.chat else None

    # -- bound methods --------------------------------------------------------

    def _bound_chat_id(self) -> int:
        if self.chat is None or self.chat.id is None:
            raise ValueError("this message has no chat; it cannot be replied to or edited")
        return self.chat.id

    def _bound_message_id(self) -> int:
        if self.id is None:
            raise ValueError("this message has no id; it cannot be edited or deleted")
        return self.id

    async def reply_text(
        self,
        text: str,
        quote: Optional[bool] = None,
        parse_mode: Optional[Any] = None,
        entities: Optional[Any] = None,
        disable_web_page_preview: Optional[bool] = None,
        disable_notification: Optional[bool] = None,
        reply_to_message_id: Optional[int] = None,
        reply_markup: Optional[Any] = None,
    ) -> Message:
        """Send a text message in this message's chat.

        Like Pyrogram: ``quote`` defaults to False in private chats and True
        everywhere else; ``reply`` is an alias of this method.
        """
        if quote is None:
            quote = self.chat is not None and self.chat.type != ChatType.PRIVATE

        if reply_to_message_id is None and quote:
            reply_to_message_id = self.id

        return await self.client.send_message(
            chat_id=self._bound_chat_id(),
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    reply = reply_text

    async def edit_text(
        self,
        text: str,
        parse_mode: Optional[Any] = None,
        entities: Optional[Any] = None,
        disable_web_page_preview: Optional[bool] = None,
        reply_markup: Optional[Any] = None,
    ) -> None:
        """Edit this message's text. (Alias: ``edit``.)

        Note: unlike Pyrogram (which returns the new Message), the PoC returns
        None — see README "compatibility status".
        """
        return await self.client.edit_message_text(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
        )

    edit = edit_text

    async def delete(self, revoke: bool = True) -> bool:
        return await self.client.delete_messages(
            chat_id=self._bound_chat_id(),
            message_ids=[self.id],
            revoke=revoke,
        )

    # -- propagation control ----------------------------------------------------

    def stop_propagation(self) -> None:
        raise StopPropagation

    def continue_propagation(self) -> None:
        raise ContinuePropagation

    # -- misc -------------------------------------------------------------------

    def __eq__(self, other: object) -> bool:
        return (
            isinstance(other, Message)
            and self.chat is not None
            and other.chat is not None
            and self.chat.id == other.chat.id
            and self.id == other.id
        )

    def __hash__(self) -> int:
        return hash((self.chat.id if self.chat else None, self.id))

    def __repr__(self) -> str:
        return f"Message(id={self.id!r}, chat={self.chat!r}, text={self.text!r})"
