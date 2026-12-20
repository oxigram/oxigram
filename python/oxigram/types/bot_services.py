"""Bots, communities and TON, past Pyrogram 2.0.106: `Community`, and the
`ManagedBotCreated`, `CommunityChatAdded`, `CommunityChatRemoved`,
`CommunityChatJoined` and `TonWalletTransfer` service messages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client


class Community(Object):
    """A community: a group of chats.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (int): The community's id.
        name (str): The community's name. ``None`` when Telegram didn't send
            it along.
    """

    def __init__(self, *, id: int, name: str | None = None) -> None:
        self.id = id
        self.name = name

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> Community | None:
        if not data:
            return None
        return cls(id=data.get("id") or 0, name=data.get("name"))


class ManagedBotCreated(Object):
    """The service message of a bot created to be managed by the current bot
    (``Message.managed_bot_created``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        bot (User): The bot created.
    """

    def __init__(self, *, bot: User | None) -> None:
        self.bot = bot

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> ManagedBotCreated:
        return cls(bot=User._parse(client, data.get("bot")))


class CommunityChatAdded(Object):
    """The service message of the chat or bot being added to a community
    (``Message.community_chat_added``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        community (Community): The community it now belongs to.
    """

    def __init__(self, *, community: Community | None) -> None:
        self.community = community

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> CommunityChatAdded:
        return cls(community=Community._from_dict(data.get("community")))


class CommunityChatRemoved(Object):
    """The service message of the chat or bot being removed from a community
    (``Message.community_chat_removed``). It holds no information.

    New in oxigram, past Pyrogram 2.0.106.
    """

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> CommunityChatRemoved:
        return cls()


class CommunityChatJoined(Object):
    """The service message of a user joining the chat from a community
    (``Message.community_chat_joined``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        community (Community): The community the chat was joined from.
    """

    def __init__(self, *, community: Community | None) -> None:
        self.community = community

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> CommunityChatJoined:
        return cls(community=Community._from_dict(data.get("community")))


class TonWalletTransfer(Object):
    """The service message of a transfer with a TON wallet
    (``Message.ton_wallet_transfer``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        transaction_id (str): The transaction's id; empty if the transfer
            isn't sent yet.
        peer_address (str): The other party's address in the TON blockchain.
        amount (str): The amount transferred, in nanograms, as a decimal
            number.
        comment (str): The comment added to the transfer. ``None`` without
            one, or when it is encrypted.
    """

    def __init__(
        self,
        *,
        transaction_id: str,
        peer_address: str,
        amount: str,
        comment: str | None = None,
    ) -> None:
        self.transaction_id = transaction_id
        self.peer_address = peer_address
        self.amount = amount
        self.comment = comment

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> TonWalletTransfer:
        return cls(
            transaction_id=data.get("transaction_id") or "",
            peer_address=data.get("peer_address") or "",
            amount=data.get("amount") or "0",
            comment=data.get("comment"),
        )
