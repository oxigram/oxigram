"""HTML widgets, past Pyrogram 2.0.106: widget messages and the queries
their widgets send to the bot."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .bot_services import TonWalletCard
from .chat import Chat
from .object import Object
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client


class Widget(Object):
    """An HTML widget a bot sent in a message (``Message.widget``).

    Bots send one with :meth:`Client.send_widget`, or send a shared one
    again with :meth:`Client.send_shared_widget`. New in oxigram, past
    Pyrogram 2.0.106.

    Attributes:
        id (str): The id of the shared widget, to send it again with
            :meth:`Client.send_shared_widget`. ``None`` when the widget
            isn't shared.
        width (int): The widget's width, in logical pixels. ``None`` when it
            takes the whole width of the message bubble.
        height (int): The widget's height, in logical pixels. ``None`` when
            its height isn't fixed.
        html (str): The widget's HTML code.
        public_data (str): The data the widget shows wherever it is shown;
            every message with a shared widget has the same. ``None`` when
            there is none.
        chat_data (str): The data of the widget in this message. ``None``
            when there is none.
    """

    def __init__(
        self,
        *,
        id: str | None = None,
        width: int | None = None,
        height: int | None = None,
        html: str = "",
        public_data: str | None = None,
        chat_data: str | None = None,
    ) -> None:
        self.id = id
        self.width = width
        self.height = height
        self.html = html
        self.public_data = public_data
        self.chat_data = chat_data

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Widget | None:
        if not data:
            return None
        return cls(
            id=data.get("id"),
            width=data.get("width"),
            height=data.get("height"),
            html=data.get("html") or "",
            public_data=data.get("public_data"),
            chat_data=data.get("chat_data"),
        )


class WidgetQueryWallet(Object):
    """A user's TON wallet, as a widget query names it
    (:class:`WidgetQueryTypeSignData`, :class:`WidgetQueryTypeSentTransaction`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        address (str): The wallet's address.
        amount (str): The wallet's balance, in nanotons, as a decimal number.
        public_key (str): The wallet's public key, hex-encoded. ``None`` when
            unknown.
        state_init (str): The serialized ``StateInit`` of the wallet's
            contract, base64-encoded. ``None`` exactly when ``public_key`` is.
    """

    def __init__(
        self,
        *,
        address: str,
        amount: str,
        public_key: str | None = None,
        state_init: str | None = None,
    ) -> None:
        self.address = address
        self.amount = amount
        self.public_key = public_key
        self.state_init = state_init

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> WidgetQueryWallet | None:
        if not data:
            return None
        return cls(
            address=data.get("address") or "",
            amount=data.get("amount") or "0",
            public_key=data.get("public_key"),
            state_init=data.get("state_init"),
        )


class WidgetQueryType(Object):
    """What a widget query holds: :class:`WidgetQueryTypeData`,
    :class:`WidgetQueryTypeSignData` or
    :class:`WidgetQueryTypeSentTransaction`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"data"``, ``"sign_data"`` or ``"sent_transaction"``.
    """

    type: str

    @staticmethod
    def _from_dict(client: Client | None, data: dict[str, Any] | None) -> WidgetQueryType | None:
        if not data:
            return None
        kind = data.get("type")
        if kind == "sign_data":
            return WidgetQueryTypeSignData(
                wallet=WidgetQueryWallet._from_dict(data.get("wallet")),
                sign_data=data.get("sign_data") or "",
            )
        if kind == "sent_transaction":
            return WidgetQueryTypeSentTransaction(
                wallet=WidgetQueryWallet._from_dict(data.get("wallet")),
                msg_hash=data.get("msg_hash") or "",
            )
        return WidgetQueryTypeData(
            wallet_card=TonWalletCard._from_dict(client, data.get("wallet_card"))
        )


class WidgetQueryTypeData(WidgetQueryType):
    """A widget query holding data for the bot.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"data"``.
        wallet_card (TonWalletCard): The TON wallet card of the user who sent
            the query, when they sent it along. ``None`` otherwise.
    """

    def __init__(self, *, wallet_card: TonWalletCard | None = None) -> None:
        self.type = "data"
        self.wallet_card = wallet_card


class WidgetQueryTypeSignData(WidgetQueryType):
    """A widget query holding data signed by a TON wallet of the user who
    sent it, for the domain ``bot<bot_id>`` (the bot's id).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"sign_data"``.
        wallet (WidgetQueryWallet): The wallet that signed the data.
        sign_data (str): The signed data, JSON-serialized.
    """

    def __init__(self, *, wallet: WidgetQueryWallet | None, sign_data: str) -> None:
        self.type = "sign_data"
        self.wallet = wallet
        self.sign_data = sign_data


class WidgetQueryTypeSentTransaction(WidgetQueryType):
    """A widget query telling the bot about a transaction sent from a TON
    wallet of the user who sent it.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"sent_transaction"``.
        wallet (WidgetQueryWallet): The wallet the transaction was sent from.
        msg_hash (str): The ``msg_hash`` of the transaction.
    """

    def __init__(self, *, wallet: WidgetQueryWallet | None, msg_hash: str) -> None:
        self.type = "sent_transaction"
        self.wallet = wallet
        self.msg_hash = msg_hash


class _WidgetQueryBase(Update):
    """The client binding and the answer the widget queries share."""

    _client: Client | None = None
    id: str

    @property
    def client(self) -> Client:
        """The client this query is bound to.

        Raises:
            ConnectionError: When the query was built by hand, not received.
        """
        if self._client is None:
            raise ConnectionError("this query is not bound to a client")
        return self._client

    async def answer(self, data: str | None = None) -> bool:
        """Answer this query, sending ``data`` back to the widget that sent it.

        A shortcut for :meth:`Client.answer_widget_query` with
        ``widget_query_id`` filled in. The answer reaches only the widget that
        sent the query, and leaves the widget's data as it is.

        Args:
            data: The data to send back to the widget, 0-1024 bytes.

        Returns:
            ``True`` on success.

        Example:
            ```python
            @app.on_widget_query()
            async def query(client, query):
                await query.answer('{"ok": true}')
            ```
        """
        return await self.client.answer_widget_query(self.id, data)


class WidgetQuery(_WidgetQueryBase):
    """A query a widget sent to the bot, from a message the bot sent or that
    was sent through it in inline mode (:meth:`Client.on_widget_query`).

    Answer it within 15 seconds with :meth:`answer`. Each user can send at
    most 5 queries in 5 seconds to the bot, from all its widgets. New in
    oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The query's unique id.
        from_user (User): The user who sent the query.
        chat (Chat): The chat of the message with the widget. ``None`` for an
            inline message.
        message_id (int): The id of the message with the widget. ``None`` for
            an inline message.
        inline_message_id (str): The id of the inline message with the
            widget. ``None`` otherwise.
        chat_instance (str): A global id of the chat the message with the
            widget was sent to.
        chat_type (str): For a widget in an inline message, the type of chat
            it was sent to: ``"sender"`` for the private chat with the user
            who sent the inline query, ``"private"``, ``"group"``,
            ``"supergroup"`` or ``"channel"``. ``None`` otherwise.
        type (WidgetQueryType): What the query holds.
        data (str): The data of the query, 1-64 bytes.
        widget_id (str): The id of the shared widget that sent the query.
            ``None`` when the widget isn't shared.
    """

    def __init__(
        self,
        *,
        id: str,
        from_user: User | None,
        type: WidgetQueryType | None,
        data: str,
        chat: Chat | None = None,
        message_id: int | None = None,
        inline_message_id: str | None = None,
        chat_instance: str | None = None,
        chat_type: str | None = None,
        widget_id: str | None = None,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.id = id
        self.from_user = from_user
        self.chat = chat
        self.message_id = message_id
        self.inline_message_id = inline_message_id
        self.chat_instance = chat_instance
        self.chat_type = chat_type
        self.type = type
        self.data = data
        self.widget_id = widget_id

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> WidgetQuery:
        chat = Chat._from_dict(data.get("chat"))
        if chat is not None and client is not None:
            chat._bind(client)
        return cls(
            id=data["id"],
            from_user=User._parse(client, data.get("from_user")),
            chat=chat,
            message_id=data.get("message_id"),
            inline_message_id=data.get("inline_message_id"),
            chat_instance=data.get("chat_instance"),
            chat_type=data.get("chat_type"),
            type=WidgetQueryType._from_dict(client, data.get("type")),
            data=data.get("data") or "",
            widget_id=data.get("widget_id"),
            client=client,
        )


class SharedWidgetQuery(_WidgetQueryBase):
    """A query a shared widget the bot created sent to the bot, from a
    message forwarded elsewhere (:meth:`Client.on_shared_widget_query`).

    Answer it within 15 seconds with :meth:`answer`. Each user can send at
    most 5 queries in 5 seconds to the bot, from all its widgets. New in
    oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The query's unique id.
        from_user (User): The user who sent the query.
        type (WidgetQueryType): What the query holds.
        data (str): The data of the query, 1-64 bytes.
        widget_id (str): The id of the shared widget that sent the query.
    """

    def __init__(
        self,
        *,
        id: str,
        from_user: User | None,
        type: WidgetQueryType | None,
        data: str,
        widget_id: str,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.id = id
        self.from_user = from_user
        self.type = type
        self.data = data
        self.widget_id = widget_id

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> SharedWidgetQuery:
        return cls(
            id=data["id"],
            from_user=User._parse(client, data.get("from_user")),
            type=WidgetQueryType._from_dict(client, data.get("type")),
            data=data.get("data") or "",
            widget_id=data.get("widget_id") or "",
            client=client,
        )


class ProfileWidgetQuery(_WidgetQueryBase):
    """A query the bot's profile widget
    (:class:`~oxigram.types.BotProfileWidget`) sent to the bot
    (:meth:`Client.on_profile_widget_query`).

    Answer it within 15 seconds with :meth:`answer`. The Bot API has no
    such update yet: it follows TDLib's ``updateNewBotProfileWidgetQuery``.
    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The query's unique id.
        from_user (User): The user who sent the query.
        type (WidgetQueryType): What the query holds.
        data (str): The data of the query, 1-64 bytes.
    """

    def __init__(
        self,
        *,
        id: str,
        from_user: User | None,
        type: WidgetQueryType | None,
        data: str,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.id = id
        self.from_user = from_user
        self.type = type
        self.data = data

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> ProfileWidgetQuery:
        return cls(
            id=data["id"],
            from_user=User._parse(client, data.get("from_user")),
            type=WidgetQueryType._from_dict(client, data.get("type")),
            data=data.get("data") or "",
            client=client,
        )
