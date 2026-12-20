"""Smaller bot updates past Pyrogram 2.0.106: `ManagedBotUpdated`,
`BotSubscriptionUpdated` and `MessageGenerationStopped`."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .chat import Chat
from .update import Update
from .user import User

if TYPE_CHECKING:
    from ..client import Client


class ManagedBotUpdated(Update):
    """A user created a bot for this bot to manage, or a managed bot's token
    or owner changed.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        user (User): The user who created the bot.
        bot (User): The managed bot.
    """

    def __init__(
        self, *, user: User | None, bot: User | None, client: Client | None = None
    ) -> None:
        self._client = client
        self.user = user
        self.bot = bot

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> ManagedBotUpdated:
        return cls(
            user=User._parse(client, data.get("user")),
            bot=User._parse(client, data.get("bot")),
            client=client,
        )


class BotSubscriptionUpdated(Update):
    """A user's paid subscription to the bot changed.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        user (User): The subscribed user.
        invoice_payload (str): The bot's payload for the subscription's
            invoice.
        state (str): The subscription's new state: ``"canceled"`` when the
            user canceled it, ``"active"`` when they re-enabled it, or
            ``"failed"`` when a payment failed.
    """

    def __init__(
        self,
        *,
        user: User | None,
        invoice_payload: str,
        state: str,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.user = user
        self.invoice_payload = invoice_payload
        self.state = state

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> BotSubscriptionUpdated:
        return cls(
            user=User._parse(client, data.get("user")),
            invoice_payload=data.get("invoice_payload") or "",
            state=data.get("state") or "",
            client=client,
        )


class MessageGenerationStopped(Update):
    """A user asked the bot to stop generating a message it streams as a
    draft.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        chat (Chat): The chat the message is generated in.
        message_thread_id (int): The thread the message is generated in.
            ``None`` outside threads.
        draft_id (int): The id of the stopped draft.
    """

    def __init__(
        self,
        *,
        chat: Chat | None,
        draft_id: int,
        message_thread_id: int | None = None,
        client: Client | None = None,
    ) -> None:
        self._client = client
        self.chat = chat
        self.message_thread_id = message_thread_id
        self.draft_id = draft_id

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> MessageGenerationStopped:
        chat = Chat._from_dict(data.get("chat"))
        if chat is not None and client is not None:
            chat._bind(client)
        return cls(
            chat=chat,
            message_thread_id=data.get("message_thread_id"),
            draft_id=data["draft_id"],
            client=client,
        )
