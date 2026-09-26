from datetime import datetime

from ..enums import ChatType
from ..errors import ContinuePropagation, StopPropagation
from .chat import Chat
from .user import User


class Message:
    """A message (Pyrogram-compatible subset, see DESIGN.md §4.3).

    Instances are built from the native schema dicts; bound methods hold a
    reference to the owning client, exactly like Pyrogram does.
    """

    def __init__(self, **kwargs):
        # Populated by _from_dict; Pyrogram allows attribute access on missing
        # data (None), so every field defaults to None.
        self.id = None
        self.text = None
        self.caption = None
        self.date = None
        self.outgoing = False
        self.service = False
        self.chat = None
        self.from_user = None
        self.sender_chat = None
        self.reply_to_message_id = None
        self.reply_to_message = None
        self.media = None
        self.command = None
        self.matches = None
        self.__dict__.update(kwargs)

    # -- construction ---------------------------------------------------------

    @classmethod
    def _from_dict(cls, client, data):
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
    def incoming(self):
        return not self.outgoing

    @property
    def _chat_id(self):
        return self.chat.id if self.chat else None

    # -- bound methods --------------------------------------------------------

    async def reply_text(
        self,
        text: str,
        quote: bool = None,
        parse_mode=None,
        entities=None,
        disable_web_page_preview: bool = None,
        disable_notification: bool = None,
        reply_to_message_id: int = None,
        reply_markup=None,
    ) -> "Message":
        """Send a text message in this message's chat.

        Like Pyrogram: ``quote`` defaults to False in private chats and True
        everywhere else; ``reply`` is an alias of this method.
        """
        if quote is None:
            quote = self.chat is not None and self.chat.type != ChatType.PRIVATE

        if reply_to_message_id is None and quote:
            reply_to_message_id = self.id

        return await self._client.send_message(
            chat_id=self.chat.id,
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
            disable_notification=disable_notification,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )

    reply = reply_text

    async def edit_text(self, text: str, parse_mode=None, entities=None,
                        disable_web_page_preview: bool = None,
                        reply_markup=None) -> None:
        """Edit this message's text. (Alias: ``edit``.)

        Note: unlike Pyrogram (which returns the new Message), the PoC returns
        None — see README "compatibility status".
        """
        return await self._client.edit_message_text(
            chat_id=self.chat.id,
            message_id=self.id,
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
        )

    edit = edit_text

    async def delete(self, revoke: bool = True) -> bool:
        return await self._client.delete_messages(
            chat_id=self.chat.id,
            message_ids=[self.id],
            revoke=revoke,
        )

    # -- propagation control ----------------------------------------------------

    def stop_propagation(self):
        raise StopPropagation

    def continue_propagation(self):
        raise ContinuePropagation

    # -- misc -------------------------------------------------------------------

    def __eq__(self, other):
        return (
            isinstance(other, Message)
            and self.chat is not None
            and other.chat is not None
            and self.chat.id == other.chat.id
            and self.id == other.id
        )

    def __hash__(self):
        return hash((self.chat.id if self.chat else None, self.id))

    def __repr__(self):
        return f"Message(id={self.id!r}, chat={self.chat!r}, text={self.text!r})"
