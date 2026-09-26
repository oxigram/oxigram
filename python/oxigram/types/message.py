from __future__ import annotations

import contextlib
import json
from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..enums import ChatType, MessageMediaType
from ..errors import ContinuePropagation, StopPropagation
from .chat import Chat
from .photo import Photo
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client


def _obj_json(obj: Any) -> Any:
    """Best-effort dict form for nested objects (``json()`` or the raw value)."""
    if obj is None or isinstance(obj, (str, int, float, bool, list)):
        return obj
    json_method = getattr(obj, "json", None)
    if callable(json_method):
        return json_method()
    return str(obj)


class Message(Update):
    """A message (Pyrogram-compatible subset, see DESIGN.md §4.3).

    Instances are built from the native schema dicts; bound methods hold a
    reference to the owning client, exactly like Pyrogram does.
    """

    def __init__(self, **kwargs: Any) -> None:
        # Every Pyrogram-visible field defaults to None so bots can do
        # `if message.photo:` style checks on data this PoC doesn't parse yet.
        self._client: Client | None = None
        self.id: int | None = None
        self.text: str | None = None
        self.caption: str | None = None
        self.date: datetime | None = None
        self.outgoing: bool = False
        self.service: bool = False
        self.chat: Chat | None = None
        self.from_user: User | None = None
        self.sender_chat: Chat | None = None
        self.reply_to_message_id: int | None = None
        self.reply_to_message: Message | None = None
        self.media: Any | None = None
        self.photo: Photo | None = None
        self.reply_markup: Any | None = None
        self.entities: Any | None = None
        self.caption_entities: Any | None = None
        self.mentioned: bool | None = None
        self.via_bot: User | None = None
        self.forward_date: int | None = None
        self.forward_from: User | None = None
        self.forward_from_chat: Chat | None = None
        self.new_chat_members: Any | None = None
        self.left_chat_member: User | None = None
        self.new_chat_title: str | None = None
        self.new_chat_photo: Any | None = None
        self.delete_chat_photo: bool | None = None
        self.group_chat_created: bool | None = None
        self.supergroup_chat_created: bool | None = None
        self.channel_chat_created: bool | None = None
        self.migrate_to_chat_id: int | None = None
        self.migrate_from_chat_id: int | None = None
        self.pinned_message: Message | None = None
        self.game_high_score: int | None = None
        self.video_chat_started: bool | None = None
        self.video_chat_ended: bool | None = None
        self.video_chat_members_invited: Any | None = None
        self.media_group_id: int | None = None
        self.has_media_spoiler: bool | None = None
        self.scheduled: bool | None = None
        self.from_scheduled: bool | None = None
        self.command: Any | None = None
        self.matches: Any | None = None
        self.__dict__.update(kwargs)

    # -- construction ---------------------------------------------------------

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> Message:
        self = cls()
        self._client = client
        self.id = data.get("id")
        self.text = data.get("text")
        self.caption = data.get("caption")
        self.date = datetime.fromtimestamp(data["date"]) if data.get("date") else None
        self.outgoing = bool(data.get("outgoing"))
        self.service = bool(data.get("service"))
        self.chat = Chat._from_dict(data.get("chat"))
        if self.chat is not None and client is not None:
            self.chat._bind(client)
        self.from_user = User._from_dict(data.get("from_user"))
        self.sender_chat = Chat._from_dict(data.get("sender_chat"))
        self.reply_to_message_id = data.get("reply_to_message_id")
        # The media tier: `media` is a `MessageMediaType` for the kinds the
        # core parses (Pyrogram's enum values) and `True` for other media,
        # exactly Pyrogram's unknown-media flag.
        media = data.get("media") or None
        if isinstance(media, str):
            # an unknown kind stays the raw schema string
            with contextlib.suppress(ValueError):
                media = MessageMediaType(media)
        self.media = media
        self.photo = Photo._from_dict(data.get("photo"))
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
    def _chat_id(self) -> int | None:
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
        quote: bool | None = None,
        parse_mode: Any | None = None,
        entities: Any | None = None,
        disable_web_page_preview: bool | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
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

    async def reply_photo(
        self,
        photo: str | bytes,
        quote: bool | None = None,
        caption: str = "",
        parse_mode: Any | None = None,
        caption_entities: Any | None = None,
        has_spoiler: bool | None = None,
        ttl_seconds: int | None = None,
        disable_notification: bool | None = None,
        reply_to_message_id: int | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Send a photo in this message's chat.

        Like Pyrogram: ``quote`` defaults to False in private chats and True
        everywhere else; ``photo`` accepts the same inputs as
        :meth:`Client.send_photo`.
        """
        if quote is None:
            quote = self.chat is not None and self.chat.type != ChatType.PRIVATE

        if reply_to_message_id is None and quote:
            reply_to_message_id = self.id

        return await self.client.send_photo(
            chat_id=self._bound_chat_id(),
            photo=photo,
            caption=caption,
            parse_mode=parse_mode,
            caption_entities=caption_entities,
            has_spoiler=has_spoiler,
            ttl_seconds=ttl_seconds,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    async def edit_text(
        self,
        text: str,
        parse_mode: Any | None = None,
        entities: Any | None = None,
        disable_web_page_preview: bool | None = None,
        reply_markup: Any | None = None,
    ) -> Message:
        """Edit this message's text. (Alias: ``edit``.)

        Returns the edited Message, like Pyrogram.
        """
        return await self.client.edit_message_text(
            chat_id=self._bound_chat_id(),
            message_id=self._bound_message_id(),
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
            reply_markup=reply_markup,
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

    # -- serialization ----------------------------------------------------------

    def json(self) -> dict[str, Any]:
        """This message as a plain dict (Pyrogram's ``Message.json`` shape)."""
        out: dict[str, Any] = {
            "message_id": self.id,
            "chat": _obj_json(self.chat),
            "from": _obj_json(self.from_user),
            "text": self.text,
            "caption": self.caption,
            "date": int(self.date.timestamp()) if self.date else None,
            "outgoing": self.outgoing,
            "service": self.service,
            "reply_to_message_id": self.reply_to_message_id,
        }
        if self.sender_chat is not None:
            out["sender_chat"] = _obj_json(self.sender_chat)
        if self.media is not None:
            out["media"] = self.media
        if self.photo is not None:
            out["photo"] = _obj_json(self.photo)
        if self.entities is not None:
            out["entities"] = self.entities
        if self.reply_markup is not None:
            out["reply_markup"] = self.reply_markup
        return out

    def __str__(self) -> str:
        return json.dumps(self.json(), indent=2, ensure_ascii=False, default=str)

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
