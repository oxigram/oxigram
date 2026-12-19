from __future__ import annotations

import base64
import logging
from typing import TYPE_CHECKING, Any, cast

from ..enums import ParseMode
from .message import Message
from .update import Update

if TYPE_CHECKING:
    from ..client import Client
    from .inline_keyboard import InlineKeyboardMarkup
    from .link_preview import LinkPreviewOptions
    from .message_entity import MessageEntity
    from .reply_keyboard import ReplyMarkup

log = logging.getLogger(__name__)


class CallbackQuery(Update):
    """An inline keyboard button press (Pyrogram-compatible subset)."""

    def __init__(
        self,
        id: str | None = None,
        from_user: Any | None = None,
        chat_instance: str | None = None,
        chat: Any | None = None,
        message_id: int | None = None,
        inline_message_id: str | None = None,
        data: str | bytes | None = None,
        game_short_name: str | None = None,
        **_extra: Any,
    ) -> None:
        self.id = id
        self.from_user = from_user
        self.chat_instance = chat_instance
        self.chat = chat
        self._message_id = message_id
        self.inline_message_id = inline_message_id
        self.data = data
        self.game_short_name = game_short_name
        self._client: Client | None = None
        self._message: Message | None = None
        self.__dict__.update(_extra)

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> CallbackQuery:
        from .chat import Chat
        from .user import User

        payload: str | bytes | None = data.get("data")
        if "data_b64" in data:
            encoded = data["data_b64"]
            payload = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        self = cls(
            id=data.get("id"),
            from_user=User._parse(client, data.get("from_user")),
            chat_instance=data.get("chat_instance"),
            chat=Chat._from_dict(data.get("chat")),
            message_id=data.get("message_id"),
            inline_message_id=data.get("inline_message_id"),
            data=payload,
            game_short_name=data.get("game_short_name"),
        )
        self._client = client
        return self

    # -- bound objects --------------------------------------------------------

    @property
    def client(self) -> Client:
        if self._client is None:
            raise ConnectionError("this CallbackQuery is not bound to a client")
        return self._client

    def _bound_id(self) -> str:
        if self.id is None:
            raise ValueError("this callback query has no id; it cannot be answered")
        return self.id

    async def _fetch_message(self) -> None:
        """Fill ``message`` as Pyrogram does: from the client's message
        cache, else fetched. A message that cannot be fetched leaves the
        stub (chat and id), which still edits and answers."""
        client = self._client
        if (
            client is None
            or self.chat is None
            or self.chat.id is None
            or self._message_id is None
            or self._message is not None
        ):
            return
        message = client.message_cache[(self.chat.id, self._message_id)]
        if message is None:
            try:
                message = await client.get_messages(self.chat.id, self._message_id)
            except Exception:
                log.debug("callback query message %s not fetched", self._message_id, exc_info=True)
                return
        if isinstance(message, Message):
            self._message = message

    @property
    def message(self) -> Message:
        """The message carrying the pressed button: the full message when it
        was cached or could be fetched, else a stub holding chat + id."""
        if self._message is None:
            if self.chat is None or self.chat.id is None or self._message_id is None:
                raise ValueError("this callback query did not come from a message")
            self._message = Message(id=self._message_id, chat=self.chat)
            self._message._client = self._client
        return self._message

    # -- bound methods (Pyrogram subset) ---------------------------------------

    async def answer(
        self,
        text: str | None = None,
        show_alert: bool = False,
        url: str | None = None,
        cache_time: int = 0,
    ) -> bool:
        """Answer this callback query (stop the client's loading spinner)."""
        await self.client.answer_callback_query(
            callback_query_id=self._bound_id(),
            text=text,
            show_alert=show_alert,
            url=url,
            cache_time=cache_time,
        )
        return True

    async def edit_message_text(
        self,
        text: str,
        parse_mode: ParseMode | None = None,
        disable_web_page_preview: bool | None = None,
        reply_markup: ReplyMarkup | None = None,
        entities: list[MessageEntity] | None = None,
        *,
        link_preview_options: LinkPreviewOptions | None = None,
    ) -> Message | bool:
        """Edit the text of the message that carried the pressed button.

        Returns the edited Message, or for a message sent through inline mode
        whether the edit was applied.
        """
        if self.inline_message_id is not None:
            return await self.client.edit_inline_text(
                inline_message_id=self.inline_message_id,
                text=text,
                parse_mode=parse_mode,
                disable_web_page_preview=disable_web_page_preview,
                reply_markup=cast("InlineKeyboardMarkup | None", reply_markup),
                link_preview_options=link_preview_options,
            )
        message = self.message
        if message.chat is None or message.chat.id is None or message.id is None:
            raise ValueError("this callback query did not come from a message")
        return await self.client.edit_message_text(
            chat_id=message.chat.id,
            message_id=message.id,
            text=text,
            parse_mode=parse_mode,
            entities=entities,
            disable_web_page_preview=disable_web_page_preview,
            reply_markup=reply_markup,
            link_preview_options=link_preview_options,
        )

    async def edit_message_caption(
        self,
        caption: str,
        parse_mode: ParseMode | None = None,
        reply_markup: ReplyMarkup | None = None,
        *,
        show_caption_above_media: bool | None = None,
    ) -> Message | bool:
        """Edit the caption of the media message that carried the pressed
        button.

        Returns the edited Message (a bool for inline-mode messages).
        """
        if self.inline_message_id is not None:
            return await self.client.edit_inline_caption(
                inline_message_id=self.inline_message_id,
                caption=caption,
                parse_mode=parse_mode,
                reply_markup=cast("InlineKeyboardMarkup | None", reply_markup),
                show_caption_above_media=show_caption_above_media,
            )
        message = self.message
        if message.chat is None or message.chat.id is None or message.id is None:
            raise ValueError("this callback query did not come from a message")
        return await self.client.edit_message_caption(
            chat_id=message.chat.id,
            message_id=message.id,
            caption=caption,
            parse_mode=parse_mode,
            reply_markup=reply_markup,
            show_caption_above_media=show_caption_above_media,
        )

    async def edit_message_media(
        self,
        media: Any,
        reply_markup: ReplyMarkup | None = None,
    ) -> Message | bool:
        """Replace the media of the message that carried the pressed button
        (an :class:`~oxigram.types.InputMedia` descriptor).

        Returns the edited Message (a bool for inline-mode messages).
        """
        if self.inline_message_id is not None:
            return await self.client.edit_inline_media(
                inline_message_id=self.inline_message_id,
                media=media,
                reply_markup=cast("InlineKeyboardMarkup | None", reply_markup),
            )
        message = self.message
        if message.chat is None or message.chat.id is None or message.id is None:
            raise ValueError("this callback query did not come from a message")
        return await self.client.edit_message_media(
            chat_id=message.chat.id,
            message_id=message.id,
            media=media,
            reply_markup=reply_markup,
        )

    async def edit_message_reply_markup(
        self, reply_markup: ReplyMarkup | None = None
    ) -> Message | bool:
        """Edit only the inline keyboard of the message that carried the
        pressed button.

        Returns the edited Message (a bool for inline-mode messages).
        """
        if self.inline_message_id is not None:
            return await self.client.edit_inline_reply_markup(
                inline_message_id=self.inline_message_id,
                reply_markup=cast("InlineKeyboardMarkup | None", reply_markup),
            )
        message = self.message
        if message.chat is None or message.chat.id is None or message.id is None:
            raise ValueError("this callback query did not come from a message")
        return await self.client.edit_message_reply_markup(
            chat_id=message.chat.id,
            message_id=message.id,
            reply_markup=reply_markup,
        )

    def __repr__(self) -> str:
        return f"CallbackQuery(id={self.id!r}, data={self.data!r})"
