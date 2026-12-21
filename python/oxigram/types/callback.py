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
    """A press of an inline keyboard button that carries ``callback_data``.

    Bots receive these through :meth:`Client.on_callback_query` handlers.
    Answer every one with :meth:`answer`, even with no text, or the user's
    app keeps showing a loading indicator on the button. It holds the subset
    of Pyrogram's fields that oxigram fills.

    Attributes:
        id (str): The query's id, which answering it needs.
        from_user (User): The user who pressed the button.
        chat_instance (str): An identifier of the chat the button's message
            is in, the same for every press there.
        chat (Chat): The chat of the message with the button; ``None`` for
            messages sent through inline mode.
        message_id (int): The id of the message with the button, read back
            as ``message.id``; ``None`` for messages sent through inline mode.
        inline_message_id (str): The id of the message with the button, for
            messages sent through inline mode; ``None`` otherwise.
        data (str | bytes): The button's ``callback_data``: a ``str``, or
            ``bytes`` when the data isn't valid UTF-8 text.
        game_short_name (str): The short name of the game to launch, when a
            game button was pressed.
        business_connection_id (str): For a button on a message of a
            connected business account's chat, the id of the business
            connection; its ``message`` carries it too, and the bound methods
            edit through it. New in oxigram, past Pyrogram 2.0.106.
    """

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
        business_connection_id: str | None = None,
        *,
        client: Client | None = None,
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
        self.business_connection_id = business_connection_id
        self._client: Client | None = None
        self._message: Message | None = None
        self.__dict__.update(_extra)
        if client is not None:
            self.bind(client)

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
            business_connection_id=data.get("business_connection_id"),
        )
        self._client = client
        return self

    # -- bound objects --------------------------------------------------------

    @property
    def client(self) -> Client:
        """The client that received this query; raises ``ConnectionError`` when there is none."""
        if self._client is None:
            raise ConnectionError("this CallbackQuery is not bound to a client")
        return self._client

    def _ephemeral(self) -> tuple[int, int, int] | None:
        """The chat, receiver and ephemeral id of the query's message when it
        is an ephemeral one, which the ephemeral edits address; ``None``
        otherwise."""
        message = self._message
        if (
            message is None
            or message.ephemeral_message_id is None
            or message.chat is None
            or message.chat.id is None
            or message.receiver_user is None
            or message.receiver_user.id is None
        ):
            return None
        return message.chat.id, message.receiver_user.id, message.ephemeral_message_id

    def _business(self) -> dict[str, Any]:
        """The edit arguments that route a bound edit through the query's
        business connection; none for an ordinary query."""
        if self.business_connection_id is None:
            return {}
        return {"business_connection_id": self.business_connection_id}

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
        """The message with the pressed button.

        The full message when the client had it cached or could fetch it,
        else a stub holding only its chat and id, which can still be edited
        and replied to. Raises ``ValueError`` for messages sent through
        inline mode, which have no chat and id.
        """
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
        """Answer this callback query, optionally showing the user a notification.

        A shortcut for :meth:`Client.answer_callback_query` with
        ``callback_query_id`` filled in. Answering stops the loading
        indicator on the button.

        Args:
            text: A notification to show the user; nothing is shown without
                it.
            show_alert: Show ``text`` as an alert the user has to dismiss,
                instead of a notification at the top of the chat.
            url: A URL for the user's app to open, such as the game's URL
                when a game button was pressed.
            cache_time: How many seconds the user's app may cache this
                answer and reuse it for presses of the same button.

        Returns:
            ``True`` on success.

        Raises:
            ValueError: When the query has no ``id``.

        Example:
            ```python
            @app.on_callback_query()
            async def on_press(client, callback_query):
                await callback_query.answer(f"You pressed {callback_query.data}")

                # or an alert the user has to close
                await callback_query.answer("Not allowed", show_alert=True)
            ```
        """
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
        """Edit the text of the message with the pressed button.

        A shortcut for :meth:`Client.edit_message_text` with ``chat_id`` and
        ``message_id`` filled in, or for :meth:`Client.edit_inline_text` when
        the message was sent through inline mode.

        Args:
            text: The new message text.
            parse_mode: How to parse ``text``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
                unless :meth:`Client.set_parse_mode` changed it.
            disable_web_page_preview: Show no link preview. Can't be combined
                with ``link_preview_options``.
            reply_markup: An inline keyboard to attach to the message.
            entities: Formatting entities to send with ``text``, instead of
                parsing it. ``text`` is then sent verbatim. Not used for
                messages sent through inline mode.
            link_preview_options: Which link to preview and how: its size,
                and whether it goes above the text.

        Returns:
            The edited message or, for a message sent through inline mode,
            whether Telegram applied the edit; ``True`` for an ephemeral
            message, which goes through the ephemeral edits.

        Raises:
            ValueError: When the query came with neither a chat message nor
                an inline message to edit.

        Example:
            ```python
            await callback_query.edit_message_text("Thanks for voting!")
            ```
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
        ephemeral = self._ephemeral()
        if ephemeral is not None:
            await self.client.edit_ephemeral_message_text(
                *ephemeral,
                text=text,
                parse_mode=parse_mode,
                entities=entities,
                reply_markup=cast("InlineKeyboardMarkup | None", reply_markup),
            )
            return True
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
            **self._business(),
        )

    async def edit_message_caption(
        self,
        caption: str,
        parse_mode: ParseMode | None = None,
        reply_markup: ReplyMarkup | None = None,
        *,
        show_caption_above_media: bool | None = None,
    ) -> Message | bool:
        """Edit the caption of the media message with the pressed button.

        A shortcut for :meth:`Client.edit_message_caption` with ``chat_id`` and
        ``message_id`` filled in, or for :meth:`Client.edit_inline_caption`
        when the message was sent through inline mode.

        Args:
            caption: The new caption.
            parse_mode: How to parse ``caption``;
                :attr:`~oxigram.enums.ParseMode.DEFAULT` (Markdown and HTML)
                unless :meth:`Client.set_parse_mode` changed it.
            reply_markup: An inline keyboard to attach to the message.
            show_caption_above_media: Show the caption above the media instead
                of below it.

        Returns:
            The edited message or, for a message sent through inline mode,
            whether Telegram applied the edit; ``True`` for an ephemeral
            message, which goes through the ephemeral edits.

        Raises:
            ValueError: When the query came with neither a chat message nor
                an inline message to edit.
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
        ephemeral = self._ephemeral()
        if ephemeral is not None:
            await self.client.edit_ephemeral_message_caption(
                *ephemeral,
                caption=caption,
                parse_mode=parse_mode,
                reply_markup=cast("InlineKeyboardMarkup | None", reply_markup),
                show_caption_above_media=show_caption_above_media,
            )
            return True
        if message.chat is None or message.chat.id is None or message.id is None:
            raise ValueError("this callback query did not come from a message")
        return await self.client.edit_message_caption(
            chat_id=message.chat.id,
            message_id=message.id,
            caption=caption,
            parse_mode=parse_mode,
            reply_markup=reply_markup,
            show_caption_above_media=show_caption_above_media,
            **self._business(),
        )

    async def edit_message_media(
        self,
        media: Any,
        reply_markup: ReplyMarkup | None = None,
    ) -> Message | bool:
        """Replace the media of the message with the pressed button.

        A shortcut for :meth:`Client.edit_message_media` with ``chat_id`` and
        ``message_id`` filled in, or for :meth:`Client.edit_inline_media`
        when the message was sent through inline mode.

        Args:
            media: The new media: an :class:`~oxigram.types.InputMediaPhoto`,
                :class:`~oxigram.types.InputMediaVideo`,
                :class:`~oxigram.types.InputMediaAnimation`,
                :class:`~oxigram.types.InputMediaAudio` or
                :class:`~oxigram.types.InputMediaDocument`, with its caption.
            reply_markup: An inline keyboard to attach to the message.

        Returns:
            The edited message or, for a message sent through inline mode,
            whether Telegram applied the edit; ``True`` for an ephemeral
            message, which goes through the ephemeral edits.

        Raises:
            ValueError: When the query came with neither a chat message nor
                an inline message to edit.
        """
        if self.inline_message_id is not None:
            return await self.client.edit_inline_media(
                inline_message_id=self.inline_message_id,
                media=media,
                reply_markup=cast("InlineKeyboardMarkup | None", reply_markup),
            )
        message = self.message
        ephemeral = self._ephemeral()
        if ephemeral is not None:
            await self.client.edit_ephemeral_message_media(
                *ephemeral,
                media=media,
                reply_markup=cast("InlineKeyboardMarkup | None", reply_markup),
            )
            return True
        if message.chat is None or message.chat.id is None or message.id is None:
            raise ValueError("this callback query did not come from a message")
        return await self.client.edit_message_media(
            chat_id=message.chat.id,
            message_id=message.id,
            media=media,
            reply_markup=reply_markup,
            **self._business(),
        )

    async def edit_message_reply_markup(
        self, reply_markup: ReplyMarkup | None = None
    ) -> Message | bool:
        """Edit only the inline keyboard of the message with the pressed button.

        A shortcut for :meth:`Client.edit_message_reply_markup` with
        ``chat_id`` and ``message_id`` filled in, or for
        :meth:`Client.edit_inline_reply_markup` when the message was sent
        through inline mode.

        Args:
            reply_markup: The new inline keyboard; ``None`` removes it.

        Returns:
            The edited message or, for a message sent through inline mode,
            whether Telegram applied the edit; ``True`` for an ephemeral
            message, which goes through the ephemeral edits.

        Raises:
            ValueError: When the query came with neither a chat message nor
                an inline message to edit.
        """
        if self.inline_message_id is not None:
            return await self.client.edit_inline_reply_markup(
                inline_message_id=self.inline_message_id,
                reply_markup=cast("InlineKeyboardMarkup | None", reply_markup),
            )
        message = self.message
        ephemeral = self._ephemeral()
        if ephemeral is not None:
            await self.client.edit_ephemeral_message_reply_markup(
                *ephemeral, reply_markup=cast("InlineKeyboardMarkup | None", reply_markup)
            )
            return True
        if message.chat is None or message.chat.id is None or message.id is None:
            raise ValueError("this callback query did not come from a message")
        return await self.client.edit_message_reply_markup(
            chat_id=message.chat.id,
            message_id=message.id,
            reply_markup=reply_markup,
            **self._business(),
        )

    def __repr__(self) -> str:
        return f"CallbackQuery(id={self.id!r}, data={self.data!r})"
