"""Gifts, past Pyrogram 2.0.106: `Gift`, `UniqueGift` and their parts, the
`GiftInfo` and `UniqueGiftInfo` service messages, and the gifts a user or
chat owns (`OwnedGifts`), and unique gifts for sale (`GiftForResale`)."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from .._compat import legacy_entities
from ..utils import timestamp_to_datetime
from .chat import Chat
from .media import Sticker
from .message_entity import MessageEntity
from .object import Object
from .user import User

if TYPE_CHECKING:
    from ..client import Client


def _chat(client: Client | None, data: dict[str, Any] | None) -> Chat | None:
    chat = Chat._from_dict(data)
    if chat is not None and client is not None:
        chat._bind(client)
    return chat


def _sticker(data: dict[str, Any] | None) -> Sticker | None:
    return Sticker(**data) if data else None


def _entities(
    client: Client | None, data: list[dict[str, Any]] | None
) -> list[MessageEntity] | None:
    return legacy_entities(client, [MessageEntity(**entity) for entity in data or []]) or None


class GiftBackground(Object):
    """The background of a gift (``Gift.background``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        center_color (int): The color in the center, in RGB format.
        edge_color (int): The color on the edges, in RGB format.
        text_color (int): The color of the text, in RGB format.
    """

    def __init__(self, *, center_color: int, edge_color: int, text_color: int) -> None:
        self.center_color = center_color
        self.edge_color = edge_color
        self.text_color = text_color

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> GiftBackground | None:
        if not data:
            return None
        return cls(
            center_color=data.get("center_color") or 0,
            edge_color=data.get("edge_color") or 0,
            text_color=data.get("text_color") or 0,
        )


class Gift(Object):
    """A regular gift, bought with Telegram Stars (``GiftInfo.gift``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (str): The gift's unique identifier.
        sticker (Sticker): The sticker that shows the gift.
        star_count (int): How many Telegram Stars it costs to send.
        upgrade_star_count (int): How many Stars it costs to upgrade the gift
            to a unique one. ``None`` if it can't be upgraded.
        is_premium (bool): Whether only Telegram Premium users can buy it.
        has_colors (bool): Whether, once upgraded, the gift can set the colors
            of its owner's name.
        total_count (int): For a limited gift, how many of it can be sent in
            all. ``None`` otherwise.
        remaining_count (int): For a limited gift, how many of it are left.
            ``None`` otherwise.
        personal_total_count (int): For a gift limited per sender, how many
            of it one sender can send. ``None`` otherwise.
        personal_remaining_count (int): For a gift limited per sender, how
            many of it the current account can still send. ``None``
            otherwise.
        background (GiftBackground): The gift's background. ``None`` if it
            has none.
        unique_gift_variant_count (int): How many different unique gifts an
            upgrade can produce. ``None`` if unknown.
        publisher_chat (Chat): The chat that published the gift. ``None`` for
            Telegram's own gifts.
    """

    def __init__(
        self,
        *,
        id: str,
        sticker: Sticker | None = None,
        star_count: int,
        upgrade_star_count: int | None = None,
        is_premium: bool = False,
        has_colors: bool = False,
        total_count: int | None = None,
        remaining_count: int | None = None,
        personal_total_count: int | None = None,
        personal_remaining_count: int | None = None,
        background: GiftBackground | None = None,
        unique_gift_variant_count: int | None = None,
        publisher_chat: Chat | None = None,
    ) -> None:
        self.id = id
        self.sticker = sticker
        self.star_count = star_count
        self.upgrade_star_count = upgrade_star_count
        self.is_premium = is_premium
        self.has_colors = has_colors
        self.total_count = total_count
        self.remaining_count = remaining_count
        self.personal_total_count = personal_total_count
        self.personal_remaining_count = personal_remaining_count
        self.background = background
        self.unique_gift_variant_count = unique_gift_variant_count
        self.publisher_chat = publisher_chat

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any] | None) -> Gift | None:
        if not data:
            return None
        return cls(
            id=data.get("id") or "",
            sticker=_sticker(data.get("sticker")),
            star_count=data.get("star_count") or 0,
            upgrade_star_count=data.get("upgrade_star_count"),
            is_premium=bool(data.get("is_premium")),
            has_colors=bool(data.get("has_colors")),
            total_count=data.get("total_count"),
            remaining_count=data.get("remaining_count"),
            personal_total_count=data.get("personal_total_count"),
            personal_remaining_count=data.get("personal_remaining_count"),
            background=GiftBackground._from_dict(data.get("background")),
            unique_gift_variant_count=data.get("unique_gift_variant_count"),
            publisher_chat=_chat(client, data.get("publisher_chat")),
        )


class UniqueGiftModel(Object):
    """The model of a unique gift (``UniqueGift.model``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        name (str): The model's name.
        sticker (Sticker): The sticker that shows the unique gift.
        rarity_per_mille (int): How many of every 1000 upgraded gifts get
            this model. Always 0 for crafted models.
        rarity (str): For a crafted model, its rarity: ``"uncommon"``,
            ``"rare"``, ``"epic"`` or ``"legendary"``. ``None`` otherwise.
    """

    def __init__(
        self,
        *,
        name: str,
        sticker: Sticker | None = None,
        rarity_per_mille: int,
        rarity: str | None = None,
    ) -> None:
        self.name = name
        self.sticker = sticker
        self.rarity_per_mille = rarity_per_mille
        self.rarity = rarity

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> UniqueGiftModel | None:
        if not data:
            return None
        return cls(
            name=data.get("name") or "",
            sticker=_sticker(data.get("sticker")),
            rarity_per_mille=data.get("rarity_per_mille") or 0,
            rarity=data.get("rarity"),
        )


class UniqueGiftSymbol(Object):
    """The symbol on the pattern of a unique gift (``UniqueGift.symbol``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        name (str): The symbol's name.
        sticker (Sticker): The sticker that shows the symbol.
        rarity_per_mille (int): How many of every 1000 upgraded gifts get
            this symbol.
    """

    def __init__(self, *, name: str, sticker: Sticker | None = None, rarity_per_mille: int) -> None:
        self.name = name
        self.sticker = sticker
        self.rarity_per_mille = rarity_per_mille

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> UniqueGiftSymbol | None:
        if not data:
            return None
        return cls(
            name=data.get("name") or "",
            sticker=_sticker(data.get("sticker")),
            rarity_per_mille=data.get("rarity_per_mille") or 0,
        )


class UniqueGiftBackdropColors(Object):
    """The colors of a unique gift's backdrop (``UniqueGiftBackdrop.colors``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        center_color (int): The color in the center, in RGB format.
        edge_color (int): The color on the edges, in RGB format.
        symbol_color (int): The color of the symbol, in RGB format.
        text_color (int): The color of the text, in RGB format.
    """

    def __init__(
        self, *, center_color: int, edge_color: int, symbol_color: int, text_color: int
    ) -> None:
        self.center_color = center_color
        self.edge_color = edge_color
        self.symbol_color = symbol_color
        self.text_color = text_color

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> UniqueGiftBackdropColors | None:
        if not data:
            return None
        return cls(
            center_color=data.get("center_color") or 0,
            edge_color=data.get("edge_color") or 0,
            symbol_color=data.get("symbol_color") or 0,
            text_color=data.get("text_color") or 0,
        )


class UniqueGiftBackdrop(Object):
    """The backdrop of a unique gift (``UniqueGift.backdrop``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        name (str): The backdrop's name.
        colors (UniqueGiftBackdropColors): The backdrop's colors.
        rarity_per_mille (int): How many of every 1000 upgraded gifts get
            this backdrop.
    """

    def __init__(
        self, *, name: str, colors: UniqueGiftBackdropColors | None, rarity_per_mille: int
    ) -> None:
        self.name = name
        self.colors = colors
        self.rarity_per_mille = rarity_per_mille

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> UniqueGiftBackdrop | None:
        if not data:
            return None
        return cls(
            name=data.get("name") or "",
            colors=UniqueGiftBackdropColors._from_dict(data.get("colors")),
            rarity_per_mille=data.get("rarity_per_mille") or 0,
        )


class UniqueGiftColors(Object):
    """The colors a unique gift lends its owner's name, replies and link
    previews (``UniqueGift.colors``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        model_custom_emoji_id (str): The custom emoji of the gift's model.
        symbol_custom_emoji_id (str): The custom emoji of the gift's symbol.
        light_theme_main_color (int): The main color in light themes, in RGB
            format.
        light_theme_other_colors (list[int]): One to three more colors for
            light themes, in RGB format.
        dark_theme_main_color (int): The main color in dark themes, in RGB
            format.
        dark_theme_other_colors (list[int]): One to three more colors for
            dark themes, in RGB format.
    """

    def __init__(
        self,
        *,
        model_custom_emoji_id: str,
        symbol_custom_emoji_id: str,
        light_theme_main_color: int,
        light_theme_other_colors: list[int],
        dark_theme_main_color: int,
        dark_theme_other_colors: list[int],
    ) -> None:
        self.model_custom_emoji_id = model_custom_emoji_id
        self.symbol_custom_emoji_id = symbol_custom_emoji_id
        self.light_theme_main_color = light_theme_main_color
        self.light_theme_other_colors = light_theme_other_colors
        self.dark_theme_main_color = dark_theme_main_color
        self.dark_theme_other_colors = dark_theme_other_colors

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> UniqueGiftColors | None:
        if not data:
            return None
        return cls(
            model_custom_emoji_id=data.get("model_custom_emoji_id") or "",
            symbol_custom_emoji_id=data.get("symbol_custom_emoji_id") or "",
            light_theme_main_color=data.get("light_theme_main_color") or 0,
            light_theme_other_colors=data.get("light_theme_other_colors") or [],
            dark_theme_main_color=data.get("dark_theme_main_color") or 0,
            dark_theme_other_colors=data.get("dark_theme_other_colors") or [],
        )


class UniqueGift(Object):
    """A gift upgraded to a unique, collectible one (``UniqueGiftInfo.gift``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        gift_id (str): The identifier of the regular gift it was upgraded
            from.
        base_name (str): The name of the regular gift it was upgraded from.
        name (str): The gift's unique name, as used in ``t.me/nft/...``
            links.
        number (int): The gift's number among the gifts upgraded from the
            same regular gift.
        model (UniqueGiftModel): The gift's model.
        symbol (UniqueGiftSymbol): The gift's symbol.
        backdrop (UniqueGiftBackdrop): The gift's backdrop.
        is_premium (bool): Whether only Telegram Premium users could buy the
            regular gift.
        is_burned (bool): Whether the gift was used to craft another one and
            is gone.
        is_from_blockchain (bool): Whether the gift is assigned from the TON
            blockchain, and so can't be resold or transferred in Telegram.
        colors (UniqueGiftColors): The colors the gift's owner can use for
            their name, replies and link previews. ``None`` if the gift
            lends none.
        publisher_chat (Chat): The chat that published the gift. ``None`` for
            Telegram's own gifts.
    """

    def __init__(
        self,
        *,
        gift_id: str,
        base_name: str,
        name: str,
        number: int,
        model: UniqueGiftModel | None = None,
        symbol: UniqueGiftSymbol | None = None,
        backdrop: UniqueGiftBackdrop | None = None,
        is_premium: bool = False,
        is_burned: bool = False,
        is_from_blockchain: bool = False,
        colors: UniqueGiftColors | None = None,
        publisher_chat: Chat | None = None,
    ) -> None:
        self.gift_id = gift_id
        self.base_name = base_name
        self.name = name
        self.number = number
        self.model = model
        self.symbol = symbol
        self.backdrop = backdrop
        self.is_premium = is_premium
        self.is_burned = is_burned
        self.is_from_blockchain = is_from_blockchain
        self.colors = colors
        self.publisher_chat = publisher_chat

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any] | None) -> UniqueGift | None:
        if not data:
            return None
        return cls(
            gift_id=data.get("gift_id") or "",
            base_name=data.get("base_name") or "",
            name=data.get("name") or "",
            number=data.get("number") or 0,
            model=UniqueGiftModel._from_dict(data.get("model")),
            symbol=UniqueGiftSymbol._from_dict(data.get("symbol")),
            backdrop=UniqueGiftBackdrop._from_dict(data.get("backdrop")),
            is_premium=bool(data.get("is_premium")),
            is_burned=bool(data.get("is_burned")),
            is_from_blockchain=bool(data.get("is_from_blockchain")),
            colors=UniqueGiftColors._from_dict(data.get("colors")),
            publisher_chat=_chat(client, data.get("publisher_chat")),
        )


class GiftInfo(Object):
    """A regular gift sent or received (``Message.gift``), or an upgrade
    paid for after the gift was sent (``Message.gift_upgrade_sent``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        gift (Gift): The gift.
        owned_gift_id (str): The received gift's identifier, for its
            receiver. ``None`` otherwise.
        convert_star_count (int): How many Telegram Stars the receiver can
            get by converting the gift. ``None`` if it can't be converted.
        prepaid_upgrade_star_count (int): How many Stars were prepaid for
            upgrading the gift. ``None`` for none.
        is_upgrade_separate (bool): Whether the upgrade was bought after the
            gift was sent.
        can_be_upgraded (bool): Whether the gift can be upgraded to a unique
            one.
        text (str): The message sent with the gift. ``None`` without one.
        entities (list[MessageEntity]): The formatting of ``text``. ``None``
            without any.
        is_private (bool): Whether the sender and the text are shown only to
            the receiver.
        unique_gift_number (int): The number reserved for the gift once
            upgraded (see ``UniqueGift.number``). ``None`` if not reserved.
    """

    def __init__(
        self,
        *,
        gift: Gift | None,
        owned_gift_id: str | None = None,
        convert_star_count: int | None = None,
        prepaid_upgrade_star_count: int | None = None,
        is_upgrade_separate: bool = False,
        can_be_upgraded: bool = False,
        text: str | None = None,
        entities: list[MessageEntity] | None = None,
        is_private: bool = False,
        unique_gift_number: int | None = None,
    ) -> None:
        self.gift = gift
        self.owned_gift_id = owned_gift_id
        self.convert_star_count = convert_star_count
        self.prepaid_upgrade_star_count = prepaid_upgrade_star_count
        self.is_upgrade_separate = is_upgrade_separate
        self.can_be_upgraded = can_be_upgraded
        self.text = text
        self.entities = entities
        self.is_private = is_private
        self.unique_gift_number = unique_gift_number

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any] | None) -> GiftInfo | None:
        if not data:
            return None
        return cls(
            gift=Gift._from_dict(client, data.get("gift")),
            owned_gift_id=data.get("owned_gift_id"),
            convert_star_count=data.get("convert_star_count"),
            prepaid_upgrade_star_count=data.get("prepaid_upgrade_star_count"),
            is_upgrade_separate=bool(data.get("is_upgrade_separate")),
            can_be_upgraded=bool(data.get("can_be_upgraded")),
            text=data.get("text"),
            entities=_entities(client, data.get("entities")),
            is_private=bool(data.get("is_private")),
            unique_gift_number=data.get("unique_gift_number"),
        )


class UniqueGiftInfo(Object):
    """A unique gift sent or received (``Message.unique_gift``).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        gift (UniqueGift): The gift.
        origin (str): Where the gift came from: ``"upgrade"`` (upgraded from
            a regular gift), ``"transfer"`` (from another user or channel),
            ``"resale"`` (bought from another user), ``"gifted_upgrade"`` (an
            upgrade bought after the gift was sent), ``"offer"`` (bought or
            sold through a purchase offer); also ``"blockchain"`` (assigned
            from the TON blockchain) and ``"craft"`` (crafted from other
            gifts), which the Bot API doesn't document.
        last_resale_currency (str): For a gift bought from another user, the
            currency paid: ``"XTR"`` for Telegram Stars or ``"TON"``.
            ``None`` otherwise.
        last_resale_amount (int): For a gift bought from another user, the
            price paid, in Stars or nanotons. ``None`` otherwise.
        owned_gift_id (str): The received gift's identifier, for its
            owner. ``None`` otherwise.
        transfer_star_count (int): How many Stars it costs to transfer the
            gift. ``None`` if the current account can't transfer it.
        next_transfer_date (datetime): When the gift can next be
            transferred, in local time; if in the past, it can be now.
            ``None`` if unknown.
        text (str): The message sent with the gift. ``None`` without one.
        entities (list[MessageEntity]): The formatting of ``text``. ``None``
            without any.
        is_private (bool): Whether the sender and the text are shown only to
            the receiver.
    """

    def __init__(
        self,
        *,
        gift: UniqueGift | None,
        origin: str,
        last_resale_currency: str | None = None,
        last_resale_amount: int | None = None,
        owned_gift_id: str | None = None,
        transfer_star_count: int | None = None,
        next_transfer_date: datetime | None = None,
        text: str | None = None,
        entities: list[MessageEntity] | None = None,
        is_private: bool = False,
    ) -> None:
        self.gift = gift
        self.origin = origin
        self.last_resale_currency = last_resale_currency
        self.last_resale_amount = last_resale_amount
        self.owned_gift_id = owned_gift_id
        self.transfer_star_count = transfer_star_count
        self.next_transfer_date = next_transfer_date
        self.text = text
        self.entities = entities
        self.is_private = is_private

    @classmethod
    def _from_dict(
        cls, client: Client | None, data: dict[str, Any] | None
    ) -> UniqueGiftInfo | None:
        if not data:
            return None
        return cls(
            gift=UniqueGift._from_dict(client, data.get("gift")),
            origin=data.get("origin") or "",
            last_resale_currency=data.get("last_resale_currency"),
            last_resale_amount=data.get("last_resale_amount"),
            owned_gift_id=data.get("owned_gift_id"),
            transfer_star_count=data.get("transfer_star_count"),
            next_transfer_date=timestamp_to_datetime(data.get("next_transfer_date")),
            text=data.get("text"),
            entities=_entities(client, data.get("entities")),
            is_private=bool(data.get("is_private")),
        )


class Gifts(Object):
    """The gifts that can be sent (:meth:`Client.get_available_gifts`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        gifts (list[Gift]): The gifts.
    """

    def __init__(self, *, gifts: list[Gift]) -> None:
        self.gifts = gifts

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> Gifts:
        gifts = (Gift._from_dict(client, gift) for gift in data.get("gifts") or [])
        return cls(gifts=[gift for gift in gifts if gift is not None])


class OwnedGift(Object):
    """A gift a user or chat owns: an :class:`OwnedGiftRegular` or an
    :class:`OwnedGiftUnique`.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"regular"`` or ``"unique"``.
    """

    type: str

    @staticmethod
    def _from_dict(client: Client | None, data: dict[str, Any]) -> OwnedGift | None:
        kind = data.get("type")
        sender = User._parse(client, data.get("sender_user"))
        send_date = timestamp_to_datetime(data.get("send_date"))
        if kind == "regular":
            gift = Gift._from_dict(client, data.get("gift"))
            if gift is None:
                return None
            return OwnedGiftRegular(
                gift=gift,
                owned_gift_id=data.get("owned_gift_id"),
                sender_user=sender,
                send_date=send_date,
                text=data.get("text"),
                entities=_entities(client, data.get("entities")),
                is_private=bool(data.get("is_private")),
                is_saved=bool(data.get("is_saved")),
                can_be_upgraded=bool(data.get("can_be_upgraded")),
                was_refunded=bool(data.get("was_refunded")),
                convert_star_count=data.get("convert_star_count"),
                prepaid_upgrade_star_count=data.get("prepaid_upgrade_star_count"),
                is_upgrade_separate=bool(data.get("is_upgrade_separate")),
                unique_gift_number=data.get("unique_gift_number"),
            )
        if kind == "unique":
            unique = UniqueGift._from_dict(client, data.get("gift"))
            if unique is None:
                return None
            return OwnedGiftUnique(
                gift=unique,
                owned_gift_id=data.get("owned_gift_id"),
                sender_user=sender,
                send_date=send_date,
                is_saved=bool(data.get("is_saved")),
                can_be_transferred=bool(data.get("can_be_transferred")),
                transfer_star_count=data.get("transfer_star_count"),
                next_transfer_date=timestamp_to_datetime(data.get("next_transfer_date")),
            )
        return None


class OwnedGiftRegular(OwnedGift):
    """A regular gift a user or chat owns.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"regular"``.
        gift (Gift): The gift.
        owned_gift_id (str): The gift's identifier, for the methods that
            manage gifts (such as :meth:`Client.convert_gift_to_stars`). Only for the gifts
            of a business account the bot manages, or of a user account or
            a chat it administers; ``None`` otherwise.
        sender_user (User): Who sent the gift, if known. ``None`` otherwise.
        send_date (datetime): When the gift was sent.
        text (str): The message sent with the gift. ``None`` without one.
        entities (list[MessageEntity]): The formatting of ``text``. ``None``
            without any.
        is_private (bool): Whether the sender and the text are shown only to
            the receiver.
        is_saved (bool): Whether the gift is shown on the owner's profile.
        can_be_upgraded (bool): Whether the gift can be upgraded to a unique
            one.
        was_refunded (bool): Whether the gift was refunded and is gone.
        convert_star_count (int): How many Telegram Stars the owner can get
            by converting the gift. ``None`` if it can't be converted.
        prepaid_upgrade_star_count (int): How many Stars were prepaid for
            upgrading the gift. ``None`` for none.
        is_upgrade_separate (bool): Whether the upgrade was bought after the
            gift was sent.
        unique_gift_number (int): The number reserved for the gift once
            upgraded (see ``UniqueGift.number``). ``None`` if not reserved.
    """

    def __init__(
        self,
        *,
        gift: Gift,
        owned_gift_id: str | None = None,
        sender_user: User | None = None,
        send_date: datetime | None = None,
        text: str | None = None,
        entities: list[MessageEntity] | None = None,
        is_private: bool = False,
        is_saved: bool = False,
        can_be_upgraded: bool = False,
        was_refunded: bool = False,
        convert_star_count: int | None = None,
        prepaid_upgrade_star_count: int | None = None,
        is_upgrade_separate: bool = False,
        unique_gift_number: int | None = None,
    ) -> None:
        self.type = "regular"
        self.gift = gift
        self.owned_gift_id = owned_gift_id
        self.sender_user = sender_user
        self.send_date = send_date
        self.text = text
        self.entities = entities
        self.is_private = is_private
        self.is_saved = is_saved
        self.can_be_upgraded = can_be_upgraded
        self.was_refunded = was_refunded
        self.convert_star_count = convert_star_count
        self.prepaid_upgrade_star_count = prepaid_upgrade_star_count
        self.is_upgrade_separate = is_upgrade_separate
        self.unique_gift_number = unique_gift_number


class OwnedGiftUnique(OwnedGift):
    """A unique gift a user or chat owns.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): Always ``"unique"``.
        gift (UniqueGift): The gift.
        owned_gift_id (str): The gift's identifier, for the methods that
            manage gifts (such as :meth:`Client.transfer_gift`). Only for the gifts
            of a business account the bot manages, or of a user account or
            a chat it administers; ``None`` otherwise.
        sender_user (User): Who sent the gift, if known. ``None`` otherwise.
        send_date (datetime): When the gift was sent.
        is_saved (bool): Whether the gift is shown on the owner's profile.
        can_be_transferred (bool): Whether the gift can be transferred to
            another owner.
        transfer_star_count (int): How many Telegram Stars a transfer costs.
            ``None`` if it can't be transferred, or for free.
        next_transfer_date (datetime): When the gift can next be
            transferred; a time in the past means now. ``None`` if unknown.
    """

    def __init__(
        self,
        *,
        gift: UniqueGift,
        owned_gift_id: str | None = None,
        sender_user: User | None = None,
        send_date: datetime | None = None,
        is_saved: bool = False,
        can_be_transferred: bool = False,
        transfer_star_count: int | None = None,
        next_transfer_date: datetime | None = None,
    ) -> None:
        self.type = "unique"
        self.gift = gift
        self.owned_gift_id = owned_gift_id
        self.sender_user = sender_user
        self.send_date = send_date
        self.is_saved = is_saved
        self.can_be_transferred = can_be_transferred
        self.transfer_star_count = transfer_star_count
        self.next_transfer_date = next_transfer_date


class OwnedGifts(Object):
    """A page of the gifts a user or chat owns.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        total_count (int): How many gifts the user or chat owns in all.
        gifts (list[OwnedGift]): This page's gifts: each an
            :class:`OwnedGiftRegular` or an :class:`OwnedGiftUnique`.
        next_offset (str): The ``offset`` of the next page. ``None`` on the
            last page.
    """

    def __init__(
        self, *, total_count: int, gifts: list[OwnedGift], next_offset: str | None = None
    ) -> None:
        self.total_count = total_count
        self.gifts = gifts
        self.next_offset = next_offset

    @classmethod
    def _from_dict(cls, client: Client | None, data: dict[str, Any]) -> OwnedGifts:
        gifts = (OwnedGift._from_dict(client, gift) for gift in data.get("gifts") or [])
        return cls(
            total_count=data.get("total_count") or 0,
            gifts=[gift for gift in gifts if gift is not None],
            next_offset=data.get("next_offset") or None,
        )


class GiftForResale(Object):
    """A unique gift for sale by its owner
    (:meth:`Client.search_gifts_for_resale`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        gift (UniqueGift): The gift.
        star_count (int): Its price in Telegram Stars, as
            :meth:`Client.send_resold_gift` pays it. ``None`` when it sells
            for TON only.
        is_ton_only (bool): Whether it sells for TON only.
    """

    def __init__(
        self, *, gift: UniqueGift, star_count: int | None = None, is_ton_only: bool = False
    ) -> None:
        self.gift = gift
        self.star_count = star_count
        self.is_ton_only = is_ton_only

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> GiftForResale | None:
        gift = UniqueGift._from_dict(client, data.get("gift"))
        if gift is None:
            return None
        return cls(
            gift=gift,
            star_count=data.get("star_count"),
            is_ton_only=bool(data.get("is_ton_only")),
        )
