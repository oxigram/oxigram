"""Bots, communities and TON, past Pyrogram 2.0.106: `Community`, the
`ManagedBotCreated`, `CommunityChatAdded`, `CommunityChatRemoved`,
`CommunityChatJoined` and `TonWalletTransfer` service messages, and TON
wallet cards (`TonWalletCard`, `TonWalletCardSticker`, `TonNft`,
`TonNftAttribute`)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .gifts import UniqueGift
from .object import Object
from .story_area import StoryAreaPosition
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


class TonNftAttribute(Object):
    """An attribute of an NFT in the TON blockchain (``TonNft.attributes``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        trait_type (str): The attribute's trait type.
        value (str): The attribute's value.
    """

    def __init__(self, *, trait_type: str, value: str) -> None:
        self.trait_type = trait_type
        self.value = value


class TonNft(Object):
    """An NFT in the TON blockchain.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        address (str): The NFT's address.
        collection_address (str): The address of the collection the NFT
            belongs to. ``None`` when unknown.
        index (str): The NFT's index in its collection, as a decimal number.
        name (str): The NFT's name.
        description (str): The NFT's description.
        attributes (list[TonNftAttribute]): The NFT's attributes. ``None``
            without any.
        gift (UniqueGift): The unique gift the NFT is. ``None`` if it is no
            gift.
    """

    def __init__(
        self,
        *,
        address: str,
        index: str,
        name: str = "",
        description: str = "",
        collection_address: str | None = None,
        attributes: list[TonNftAttribute] | None = None,
        gift: UniqueGift | None = None,
    ) -> None:
        self.address = address
        self.collection_address = collection_address
        self.index = index
        self.name = name
        self.description = description
        self.attributes = attributes
        self.gift = gift

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> TonNft:
        attributes = data.get("attributes")
        return cls(
            address=data.get("address") or "",
            collection_address=data.get("collection_address"),
            index=data.get("index") or "0",
            name=data.get("name") or "",
            description=data.get("description") or "",
            attributes=(
                [
                    TonNftAttribute(
                        trait_type=a.get("trait_type") or "", value=a.get("value") or ""
                    )
                    for a in attributes
                ]
                if attributes is not None
                else None
            ),
            gift=UniqueGift._from_dict(client, data.get("gift")),
        )


class TonWalletCardSticker(Object):
    """A sticker on a TON wallet card (``TonWalletCard.stickers``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        position (StoryAreaPosition): Where the sticker sits on the card, in
            percent of the card's size (the Bot API's ``AreaPosition``).
        nft (TonNft): The NFT the sticker shows.
    """

    def __init__(self, *, position: StoryAreaPosition, nft: TonNft) -> None:
        self.position = position
        self.nft = nft


class TonWalletCard(Object):
    """The TON wallet card a user shows everyone on their profile page
    (``Chat.ton_wallet_card``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        address (str): The wallet's address.
        amount (str): The wallet's balance, in nanotons, as a decimal
            number.
        stickers (list[TonWalletCardSticker]): The stickers placed on the
            card.
        background_nft_address (str): The address of the NFT, among the
            stickers', whose colors make the card's background. ``None`` for
            the default background.
    """

    def __init__(
        self,
        *,
        address: str,
        amount: str,
        stickers: list[TonWalletCardSticker] | None = None,
        background_nft_address: str | None = None,
    ) -> None:
        self.address = address
        self.amount = amount
        self.stickers = stickers or []
        self.background_nft_address = background_nft_address

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any] | None) -> TonWalletCard | None:
        if not data:
            return None
        return cls(
            address=data.get("address") or "",
            amount=data.get("amount") or "0",
            stickers=[
                TonWalletCardSticker(
                    position=StoryAreaPosition(**sticker["position"]),
                    nft=TonNft._from_dict(client, sticker.get("nft") or {}),
                )
                for sticker in data.get("stickers") or []
            ],
            background_nft_address=data.get("background_nft_address"),
        )
