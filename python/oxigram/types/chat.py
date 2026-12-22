from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..enums import ChatMembersFilter, ChatType
from ..utils import timestamp_to_datetime
from ._from_dict import FromDict
from .object import SparseObject
from .profile import ChatPhoto
from .profile import restrictions as _restrictions
from .service import ChatReactions

if TYPE_CHECKING:
    from collections.abc import AsyncIterator, Iterable

    from ..client import Client
    from .bot_services import Community, TonWalletCard
    from .bots import BotProfileWidget
    from .chat_info import (
        AcceptedGiftTypes,
        Birthdate,
        BusinessIntro,
        BusinessLocation,
        BusinessOpeningHours,
        UserRating,
    )
    from .chat_member import ChatMember
    from .gifts import UniqueGiftColors
    from .media import Audio
    from .message import Message
    from .profile import Restriction
    from .share_themes import ChatShareTheme
    from .user import User


class Chat(SparseObject, FromDict):
    """A chat: a private conversation, a bot, a basic group, a supergroup or a channel.

    Chats that come from updates and client methods are bound to the client
    that received them, so the bound methods (:meth:`get_member`,
    :meth:`ban_member`, ...) work. On a chat that isn't bound (built by hand,
    or unpickled without :meth:`~oxigram.types.Object.bind`) they raise
    ``ConnectionError``. The full-chat details (``bio``, ``description``,
    ``invite_link``, ``pinned_message``, ...) are filled only by
    :meth:`Client.get_chat`; elsewhere they are ``None``.

    Attributes:
        id (int): The chat's id. Users and bots have positive ids, basic
            groups negative ones, and supergroups and channels negative ids
            starting with ``-100``.
        type (ChatType): What kind of chat this is.
        title (str): The title of a group, supergroup or channel. ``None``
            for private chats.
        username (str): The chat's public username, without ``@``.
        first_name (str): The user's first name, in private chats and bots.
        last_name (str): The user's last name, in private chats and bots.
        dc_id (int): The data center that stores the chat's photo. ``None``
            when the chat has no photo.
        bio (str): The user's bio, in private chats. Filled by
            :meth:`Client.get_chat`.
        description (str): The description of a group, supergroup or
            channel. Filled by :meth:`Client.get_chat`.
        members_count (int): How many members the group, supergroup or
            channel has, when Telegram includes the count.
        invite_link (str): The chat's primary invite link, when the account
            can see it. Filled by :meth:`Client.get_chat`.
        has_protected_content (bool): Whether the chat's messages can't be
            forwarded or saved.
        sticker_set_name (str): The short name of the supergroup's sticker
            set. Filled by :meth:`Client.get_chat`.
        can_set_sticker_set (bool): Whether the account may set the
            supergroup's sticker set. Filled by :meth:`Client.get_chat`.
        linked_chat (Chat): A channel's discussion group, or the channel a
            discussion group belongs to. Filled by :meth:`Client.get_chat`.
        pinned_message (Message): The chat's pinned message. Filled by
            :meth:`Client.get_chat`.
        distance (int): How far away the chat is, in meters. Filled by
            :meth:`Client.get_nearby_chats`.
        is_verified (bool): Whether Telegram verified the user or channel.
        is_restricted (bool): Whether the chat is restricted; see
            ``restrictions`` for why.
        is_creator (bool): Whether the account created the group,
            supergroup or channel.
        is_scam (bool): Whether Telegram flagged the chat as a scam.
        is_fake (bool): Whether Telegram flagged the chat as impersonating
            someone.
        is_support (bool): Whether the user is official Telegram support.
        photo (ChatPhoto): The chat's current profile photo.
        restrictions (list[Restriction]): Why the chat is restricted, and on
            which platforms. ``None`` when it isn't.
        permissions (ChatPermissions): What members of a group or
            supergroup may do by default.
        available_reactions (ChatReactions): The reactions the group,
            supergroup or channel allows. Filled by :meth:`Client.get_chat`.
        send_as_chat (Chat): The identity the account sends as in this chat.
            oxigram doesn't fill it, so it is always ``None``; see
            :meth:`Client.get_send_as_chats`.
        is_forum (bool): ``True`` for a supergroup with forum topics,
            ``None`` otherwise.
        is_direct_messages (bool): ``True`` for the direct messages chat of a
            channel, ``None`` otherwise. New in oxigram, past Pyrogram
            2.0.106.
        accent_color_id (int): The accent color of the chat's name and of the
            backgrounds of its photo, reply headers and link previews: one of
            Telegram's accent colors. New in oxigram, past Pyrogram 2.0.106.
        background_custom_emoji_id (str): The custom emoji the chat chose for
            its reply header and link preview backgrounds. New in oxigram,
            past Pyrogram 2.0.106.
        profile_accent_color_id (int): The accent color of the chat's profile
            background. New in oxigram, past Pyrogram 2.0.106.
        profile_background_custom_emoji_id (str): The custom emoji the chat
            chose for its profile background. New in oxigram, past Pyrogram
            2.0.106.
        emoji_status_custom_emoji_id (str): The custom emoji of the chat's
            emoji status, or of the user's in a private chat. New in oxigram,
            past Pyrogram 2.0.106.
        emoji_status_expiration_date (datetime): When the emoji status
            expires. ``None`` if it doesn't. New in oxigram, past Pyrogram
            2.0.106.
        active_usernames (list[str]): Every active username of the chat or
            user. New in oxigram, past Pyrogram 2.0.106.
        unique_gift_colors (UniqueGiftColors): The colors of a unique gift the
            chat uses for its name, replies and link previews. New in oxigram,
            past Pyrogram 2.0.106.
        max_reaction_count (int): How many reactions a message of the chat
            can have at most. Filled by :meth:`Client.get_chat`. New in
            oxigram, past Pyrogram 2.0.106.
        unrestrict_boost_count (int): How many boosts a member of the
            supergroup must give it to ignore slow mode and the chat's
            permissions. Filled by :meth:`Client.get_chat`. New in oxigram,
            past Pyrogram 2.0.106.
        custom_emoji_sticker_set_name (str): The name of the supergroup's
            custom emoji set, whose emoji every member may use in it. Filled
            by :meth:`Client.get_chat`. New in oxigram, past Pyrogram
            2.0.106.
        has_visible_history (bool): Whether new members of the supergroup
            see the messages sent before they joined. Filled by
            :meth:`Client.get_chat`. New in oxigram, past Pyrogram 2.0.106.
        business_intro (BusinessIntro): The start page of a Telegram
            Business account, in private chats. Filled by
            :meth:`Client.get_chat`. New in oxigram, past Pyrogram 2.0.106.
        business_location (BusinessLocation): Where the Telegram Business
            account is, in private chats. Filled by :meth:`Client.get_chat`.
            New in oxigram, past Pyrogram 2.0.106.
        business_opening_hours (BusinessOpeningHours): When the Telegram
            Business account is open, in private chats. Filled by
            :meth:`Client.get_chat`. New in oxigram, past Pyrogram 2.0.106.
        birthdate (Birthdate): The user's date of birth, in private chats.
            Filled by :meth:`Client.get_chat`. New in oxigram, past Pyrogram
            2.0.106.
        personal_chat (Chat): The user's personal channel, in private chats.
            Filled by :meth:`Client.get_chat`. New in oxigram, past Pyrogram
            2.0.106.
        can_send_paid_media (bool): ``True`` when paid media can be sent or
            forwarded to the channel, ``None`` otherwise. Filled by
            :meth:`Client.get_chat`. New in oxigram, past Pyrogram 2.0.106.
        accepted_gift_types (AcceptedGiftTypes): The kinds of gifts the user
            accepts, in private chats. Filled by :meth:`Client.get_chat`. New
            in oxigram, past Pyrogram 2.0.106.
        paid_message_star_count (int): How many Telegram Stars a message to
            the user or supergroup costs. ``None`` when messages are free.
            Filled by :meth:`Client.get_chat`. New in oxigram, past Pyrogram
            2.0.106.
        rating (UserRating): The user's rating, in private chats. Filled by
            :meth:`Client.get_chat`. New in oxigram, past Pyrogram 2.0.106.
        first_profile_audio (Audio): The first audio on the user's profile,
            in private chats. Filled by :meth:`Client.get_chat`. New in
            oxigram, past Pyrogram 2.0.106.
        parent_chat (Chat): For a channel's direct messages chat, the
            channel. Filled by :meth:`Client.get_chat`. New in oxigram, past
            Pyrogram 2.0.106.
        guard_bot (User): The bot that processes the chat's join requests,
            when the account administers the chat. Filled by
            :meth:`Client.get_chat`. New in oxigram, past Pyrogram 2.0.106.
        profile_widget (BotProfileWidget): The widget a bot shows instead of
            its profile page. Filled by :meth:`Client.get_chat`. New in
            oxigram, past Pyrogram 2.0.106.
        community (Community): The community the chat or bot belongs to.
            Filled by :meth:`Client.get_chat`. New in oxigram, past Pyrogram
            2.0.106.
        ton_wallet_card (TonWalletCard): The TON wallet card the user shows
            on their profile page, in private chats. Filled by
            :meth:`Client.get_chat`. New in oxigram, past Pyrogram 2.0.106.
        share_theme (ChatShareTheme): The theme of the screen for sharing a
            link to the user or chat; ``None`` for the default one. Filled by
            :meth:`Client.get_chat`. New in oxigram, past Pyrogram 2.0.106.
    """

    def __init__(
        self,
        id: int | None = None,
        type: str | None = None,
        title: str | None = None,
        username: str | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        dc_id: int | None = None,
        bio: str | None = None,
        description: str | None = None,
        members_count: int | None = None,
        invite_link: str | None = None,
        has_protected_content: bool | None = None,
        sticker_set_name: str | None = None,
        can_set_sticker_set: bool | None = None,
        linked_chat: Chat | dict[str, Any] | None = None,
        pinned_message: Message | None = None,
        distance: int | None = None,
        is_verified: bool | None = None,
        is_restricted: bool | None = None,
        is_creator: bool | None = None,
        is_scam: bool | None = None,
        is_fake: bool | None = None,
        is_support: bool | None = None,
        photo: dict[str, Any] | ChatPhoto | None = None,
        restrictions: list[dict[str, Any]] | list[Restriction] | None = None,
        permissions: dict[str, Any] | ChatPermissions | None = None,
        available_reactions: Any | None = None,
        send_as_chat: Chat | None = None,
        is_forum: bool | None = None,
        is_direct_messages: bool | None = None,
        *,
        accent_color_id: int | None = None,
        background_custom_emoji_id: str | None = None,
        profile_accent_color_id: int | None = None,
        profile_background_custom_emoji_id: str | None = None,
        emoji_status_custom_emoji_id: str | None = None,
        emoji_status_expiration_date: int | datetime | None = None,
        active_usernames: list[str] | None = None,
        unique_gift_colors: dict[str, Any] | UniqueGiftColors | None = None,
        max_reaction_count: int | None = None,
        unrestrict_boost_count: int | None = None,
        custom_emoji_sticker_set_name: str | None = None,
        has_visible_history: bool | None = None,
        business_intro: dict[str, Any] | BusinessIntro | None = None,
        business_location: dict[str, Any] | BusinessLocation | None = None,
        business_opening_hours: dict[str, Any] | BusinessOpeningHours | None = None,
        birthdate: dict[str, Any] | Birthdate | None = None,
        personal_chat: dict[str, Any] | Chat | None = None,
        can_send_paid_media: bool | None = None,
        accepted_gift_types: dict[str, Any] | AcceptedGiftTypes | None = None,
        paid_message_star_count: int | None = None,
        rating: dict[str, Any] | UserRating | None = None,
        first_profile_audio: dict[str, Any] | Audio | None = None,
        parent_chat: dict[str, Any] | Chat | None = None,
        guard_bot: dict[str, Any] | User | None = None,
        profile_widget: dict[str, Any] | BotProfileWidget | None = None,
        community: dict[str, Any] | Community | None = None,
        ton_wallet_card: dict[str, Any] | TonWalletCard | None = None,
        share_theme: dict[str, Any] | ChatShareTheme | None = None,
        client: Client | None = None,
        **_extra: Any,
    ) -> None:
        from .bot_services import Community, TonWalletCard
        from .bots import BotProfileWidget
        from .chat_info import (
            AcceptedGiftTypes,
            Birthdate,
            BusinessIntro,
            BusinessLocation,
            BusinessOpeningHours,
            UserRating,
        )
        from .gifts import UniqueGiftColors
        from .media import Audio
        from .share_themes import ChatShareTheme
        from .user import User

        self.id = id
        self.type: ChatType | None = ChatType(type) if type is not None else None
        self.title = title
        self.username = username
        self.first_name = first_name
        self.last_name = last_name
        self.dc_id = dc_id
        self.bio = bio
        self.description = description
        self.members_count = members_count
        self.invite_link = invite_link
        self.has_protected_content = has_protected_content
        self.sticker_set_name = sticker_set_name
        self.can_set_sticker_set = can_set_sticker_set
        self.linked_chat: Chat | None = (
            Chat._from_dict(linked_chat) if isinstance(linked_chat, dict) else linked_chat
        )
        self.pinned_message: Message | None = pinned_message
        self.distance = distance
        self.is_verified = is_verified
        self.is_restricted = is_restricted
        self.is_creator = is_creator
        self.is_scam = is_scam
        self.is_fake = is_fake
        self.is_support = is_support
        self.photo = ChatPhoto(**photo) if isinstance(photo, dict) else photo
        self.restrictions: list[Restriction] | None = (
            _restrictions(restrictions) if restrictions else None
        )
        self.permissions: ChatPermissions | None = (
            ChatPermissions._from_dict(permissions)
            if isinstance(permissions, dict)
            else permissions
        )
        self.available_reactions: ChatReactions | None = (
            ChatReactions._from_dict(available_reactions)
            if isinstance(available_reactions, dict)
            else available_reactions
        )
        self.send_as_chat = send_as_chat
        # Past Pyrogram 2.0.106: True for forums, None otherwise.
        self.is_forum = is_forum
        # Past Pyrogram 2.0.106: True for a channel's direct messages chat.
        self.is_direct_messages = is_direct_messages
        # past Pyrogram 2.0.106: colors, emoji status and usernames
        self.accent_color_id = accent_color_id
        self.background_custom_emoji_id = background_custom_emoji_id
        self.profile_accent_color_id = profile_accent_color_id
        self.profile_background_custom_emoji_id = profile_background_custom_emoji_id
        self.emoji_status_custom_emoji_id = emoji_status_custom_emoji_id
        self.emoji_status_expiration_date: datetime | None = (
            timestamp_to_datetime(emoji_status_expiration_date)
            if isinstance(emoji_status_expiration_date, int)
            else emoji_status_expiration_date
        )
        self.active_usernames = active_usernames
        self.unique_gift_colors: UniqueGiftColors | None = (
            UniqueGiftColors._from_dict(unique_gift_colors)
            if isinstance(unique_gift_colors, dict)
            else unique_gift_colors
        )
        # past Pyrogram 2.0.106: full-chat details, filled by get_chat
        self.max_reaction_count = max_reaction_count
        self.unrestrict_boost_count = unrestrict_boost_count
        self.custom_emoji_sticker_set_name = custom_emoji_sticker_set_name
        self.has_visible_history = has_visible_history
        self.business_intro: BusinessIntro | None = (
            BusinessIntro._from_dict(business_intro)
            if isinstance(business_intro, dict)
            else business_intro
        )
        self.business_location: BusinessLocation | None = (
            BusinessLocation._from_dict(business_location)
            if isinstance(business_location, dict)
            else business_location
        )
        self.business_opening_hours: BusinessOpeningHours | None = (
            BusinessOpeningHours._from_dict(business_opening_hours)
            if isinstance(business_opening_hours, dict)
            else business_opening_hours
        )
        self.birthdate: Birthdate | None = (
            Birthdate._from_dict(birthdate) if isinstance(birthdate, dict) else birthdate
        )
        self.personal_chat: Chat | None = (
            Chat._from_dict(personal_chat) if isinstance(personal_chat, dict) else personal_chat
        )
        self.can_send_paid_media = can_send_paid_media
        self.accepted_gift_types: AcceptedGiftTypes | None = (
            AcceptedGiftTypes._from_dict(accepted_gift_types)
            if isinstance(accepted_gift_types, dict)
            else accepted_gift_types
        )
        self.paid_message_star_count = paid_message_star_count
        self.rating: UserRating | None = (
            UserRating._from_dict(rating) if isinstance(rating, dict) else rating
        )
        self.first_profile_audio: Audio | None = (
            Audio(**first_profile_audio)
            if isinstance(first_profile_audio, dict)
            else first_profile_audio
        )
        self.parent_chat: Chat | None = (
            Chat._from_dict(parent_chat) if isinstance(parent_chat, dict) else parent_chat
        )
        self.guard_bot: User | None = (
            User._from_dict(guard_bot) if isinstance(guard_bot, dict) else guard_bot
        )
        self.profile_widget: BotProfileWidget | None = (
            BotProfileWidget._from_dict(profile_widget)
            if isinstance(profile_widget, dict)
            else profile_widget
        )
        self.community: Community | None = (
            Community._from_dict(community) if isinstance(community, dict) else community
        )
        self.ton_wallet_card: TonWalletCard | None = (
            TonWalletCard._from_dict(None, ton_wallet_card)
            if isinstance(ton_wallet_card, dict)
            else ton_wallet_card
        )
        self.share_theme: ChatShareTheme | None = (
            ChatShareTheme._from_dict(None, share_theme)
            if isinstance(share_theme, dict)
            else share_theme
        )
        self._client: Client | None = None
        self._drop_defaults()
        if client is not None:
            self.bind(client)

    # -- client binding ------------------------------------------------------

    def _bind(self, client: Client) -> Chat:
        self._client = client
        return self

    def _bound_client(self) -> Client:
        if self._client is None:
            raise ConnectionError("this Chat is not bound to a client")
        return self._client

    def _bound_id(self) -> int:
        if self.id is None:
            raise ValueError("this chat has no id")
        return self.id

    # -- bound methods (Pyrogram subset) --------------------------------------

    async def get_member(self, user_id: int) -> ChatMember:
        """Get one member of this chat: a shortcut for :meth:`Client.get_chat_member`.

        Args:
            user_id: The member: a numeric user id, a username (with or
                without ``@``), or ``"me"`` / ``"self"`` for yourself.

        Returns:
            The member, with their status and rights in this chat.

        Example:
            ```python
            member = await chat.get_member(user_id)
            print(member.status)
            ```
        """
        return await self._bound_client().get_chat_member(self._bound_id(), user_id)

    def get_members(
        self,
        query: str = "",
        limit: int = 0,
        filter: ChatMembersFilter = ChatMembersFilter.SEARCH,
    ) -> AsyncIterator[ChatMember]:
        """Iterate over the members of this chat: a shortcut for :meth:`Client.get_chat_members`.

        Args:
            query: Text to search members by. Applies only with the
                ``SEARCH``, ``BANNED`` and ``RESTRICTED`` filters; basic
                groups ignore it.
            limit: How many members to yield at most. ``0``, the default,
                yields all of them.
            filter: Which members to list. Basic groups ignore it and list
                everyone.

        Yields:
            The chat's members, as :class:`~oxigram.types.ChatMember`.

        Example:
            ```python
            from oxigram import enums

            async for member in chat.get_members(filter=enums.ChatMembersFilter.ADMINISTRATORS):
                print(member.user.first_name)
            ```
        """
        return self._bound_client().get_chat_members(self._bound_id(), query, limit, filter)

    async def get_members_count(self) -> int:
        """Count the members of this chat: a shortcut for :meth:`Client.get_chat_members_count`.

        Returns:
            How many members the chat has.
        """
        return await self._bound_client().get_chat_members_count(self._bound_id())

    async def ban_member(
        self, user_id: int | str, until_date: datetime | None = None
    ) -> Message | bool:
        """Ban a member from this chat: a shortcut for :meth:`Client.ban_chat_member`.

        The member is removed. In supergroups and channels they can't come
        back until unbanned or until the ban expires; in basic groups they
        can be added back.

        Args:
            user_id: The member to ban: a numeric user id or a username
                (with or without ``@``).
            until_date: When the ban ends. Bans forever if omitted.

        Returns:
            The service message announcing the removal when Telegram sends
            one, otherwise ``True``.

        Example:
            ```python
            await chat.ban_member(user_id)
            ```
        """
        return await self._bound_client().ban_chat_member(self._bound_id(), user_id, until_date)

    async def unban_member(self, user_id: int) -> bool:
        """Unban a user from this chat: a shortcut for :meth:`Client.unban_chat_member`.

        Args:
            user_id: The user to unban: a numeric user id or a username
                (with or without ``@``).

        Returns:
            ``True`` on success.
        """
        return await self._bound_client().unban_chat_member(self._bound_id(), user_id)

    async def restrict_member(
        self,
        user_id: int | str,
        permissions: ChatPermissions,
        until_date: datetime | None = None,
    ) -> Chat:
        """Restrict what a member of this chat can do: a shortcut for
        :meth:`Client.restrict_chat_member`.

        Args:
            user_id: The member to restrict: a numeric user id or a username
                (with or without ``@``).
            permissions: What the member may still do. A right left out is
                not granted, so ``ChatPermissions()`` mutes them.
            until_date: When the restriction ends. Restricts forever if
                omitted.

        Returns:
            The chat.

        Example:
            ```python
            from oxigram.types import ChatPermissions

            # Mute
            await chat.restrict_member(user_id, ChatPermissions())
            ```
        """
        return await self._bound_client().restrict_chat_member(
            self._bound_id(), user_id, permissions, until_date
        )

    async def promote_member(
        self,
        user_id: int | str,
        privileges: ChatPrivileges | None = None,
    ) -> bool:
        """Promote a member of this chat to administrator: a shortcut for
        :meth:`Client.promote_chat_member`.

        Args:
            user_id: The member to promote: a numeric user id or a username
                (with or without ``@``).
            privileges: The administrator rights to give. Omitted, the
                member gets ``ChatPrivileges()``'s defaults (only
                ``can_manage_chat``). Rights that are all ``False`` demote
                them.

        Returns:
            ``True`` on success.

        Example:
            ```python
            from oxigram.types import ChatPrivileges

            await chat.promote_member(user_id, ChatPrivileges(can_delete_messages=True))
            ```
        """
        return await self._bound_client().promote_chat_member(self._bound_id(), user_id, privileges)

    async def add_members(
        self, user_ids: int | str | Iterable[int | str], forward_limit: int = 100
    ) -> bool:
        """Add users to this chat: a shortcut for :meth:`Client.add_chat_members`.

        Args:
            user_ids: The user, or an iterable of users, to add: numeric user
                ids or usernames (with or without ``@``).
            forward_limit: In a basic group, how many earlier messages the
                new members get to see.

        Returns:
            ``True`` on success.
        """
        return await self._bound_client().add_chat_members(
            self._bound_id(), user_ids, forward_limit
        )

    async def join(self) -> Chat:
        """Join this chat: a shortcut for :meth:`Client.join_chat`.

        The chat is joined by its username when it has one, otherwise by its
        id, which works for public supergroups and channels.

        Returns:
            The joined chat.
        """
        return await self._bound_client().join_chat(self.username or self._bound_id())

    async def leave(self) -> bool:
        """Leave this chat: a shortcut for :meth:`Client.leave_chat`.

        Returns:
            ``True`` on success.

        Raises:
            ValueError: When this is a private chat, not a group or channel.
        """
        return await self._bound_client().leave_chat(self._bound_id())

    async def archive(self) -> bool:
        """Move this chat to the archive: a shortcut for :meth:`Client.archive_chats`.

        Returns:
            ``True`` on success.
        """
        return await self._bound_client().archive_chats(self._bound_id())

    async def unarchive(self) -> bool:
        """Move this chat out of the archive: a shortcut for :meth:`Client.unarchive_chats`.

        Returns:
            ``True`` on success.
        """
        return await self._bound_client().unarchive_chats(self._bound_id())

    async def mark_unread(self) -> bool:
        """Mark this chat as unread: a shortcut for :meth:`Client.mark_chat_unread`.

        Returns:
            ``True`` on success.
        """
        return await self._bound_client().mark_chat_unread(self._bound_id())

    async def set_title(self, title: str) -> bool:
        """Change this chat's title: a shortcut for :meth:`Client.set_chat_title`.

        Args:
            title: The new title.

        Returns:
            ``True`` on success.

        Raises:
            ValueError: When this is a private chat, not a group or channel.
        """
        return await self._bound_client().set_chat_title(self._bound_id(), title)

    async def set_description(self, description: str) -> bool:
        """Change this chat's description: a shortcut for :meth:`Client.set_chat_description`.

        Args:
            description: The new description.

        Returns:
            ``True`` on success.

        Raises:
            ValueError: When this is a private chat, not a group or channel.
        """
        return await self._bound_client().set_chat_description(self._bound_id(), description)

    async def set_photo(
        self, *, photo: Any = None, video: Any = None, video_start_ts: float | None = None
    ) -> bool:
        """Change this chat's photo: a shortcut for :meth:`Client.set_chat_photo`.

        Pass either ``photo`` or ``video``.

        Args:
            photo: The new photo: a local file path, a binary file object, or
                the ``file_id`` of a photo already on Telegram.
            video: An animated photo instead: a local file path or a binary
                file object.
            video_start_ts: The moment of ``video``, in seconds, to show as
                the still image.

        Returns:
            ``True`` on success.

        Raises:
            ValueError: When this is a private chat, not a group or channel.
        """
        return await self._bound_client().set_chat_photo(
            self._bound_id(), photo=photo, video=video, video_start_ts=video_start_ts
        )

    async def set_protected_content(self, enabled: bool) -> bool:
        """Turn content protection on or off: a shortcut for
        :meth:`Client.set_chat_protected_content`.

        With protection on, the chat's messages can't be forwarded or saved.

        Args:
            enabled: Turn protection on; ``False`` turns it off.

        Returns:
            ``True`` on success.
        """
        return await self._bound_client().set_chat_protected_content(self._bound_id(), enabled)

    async def export_invite_link(self) -> str:
        """Renew this chat's primary invite link: a shortcut for
        :meth:`Client.export_chat_invite_link`.

        The previous primary link is revoked.

        Returns:
            The new invite link.
        """
        return await self._bound_client().export_chat_invite_link(self._bound_id())

    async def unpin_all_messages(self) -> bool:
        """Unpin every pinned message of this chat: a shortcut for
        :meth:`Client.unpin_all_chat_messages`.

        Returns:
            ``True`` on success.
        """
        return await self._bound_client().unpin_all_chat_messages(self._bound_id())

    # -- misc -------------------------------------------------------------------

    @property
    def name(self) -> str:
        """The chat's display name: the user's full name in private chats and bots, the title
        otherwise."""
        if self.type in (ChatType.PRIVATE, ChatType.BOT):
            if not self.first_name:
                return self.last_name or ""
            if self.last_name:
                return f"{self.first_name} {self.last_name}"
            return self.first_name
        return self.title or ""

    def json(self) -> dict[str, Any]:
        """This chat's basic fields as a plain dict.

        Returns:
            A dict with ``id``, ``type`` (as its string value), ``title`` and
            ``username``, plus ``dc_id`` when it is known.
        """
        out: dict[str, Any] = {
            "id": self.id,
            "type": self.type.value if self.type else None,
            "title": self.title,
            "username": self.username,
        }
        if self.dc_id is not None:
            out["dc_id"] = self.dc_id
        return out

    def __repr__(self) -> str:
        return f"Chat(id={self.id!r}, type={self.type!r}, title={self.title!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Chat) and self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)


Chat._declare_parameters()


class ChatPrivileges(FromDict):
    """What an administrator is allowed to do in a chat.

    Pass one to :meth:`Client.promote_chat_member`; received members carry
    one in :attr:`~oxigram.types.ChatMember.privileges`. Built by hand, every
    right is off except ``can_manage_chat``.

    Attributes:
        can_manage_chat (bool): Can see the admin log, the member list and
            other details reserved for administrators.
        can_delete_messages (bool): Can delete other members' messages.
        can_manage_video_chats (bool): Can start and manage video chats.
        can_restrict_members (bool): Can ban and restrict members.
        can_promote_members (bool): Can add new administrators.
        can_change_info (bool): Can change the chat's title, photo and other
            settings.
        can_invite_users (bool): Can invite users and manage invite links.
        can_post_messages (bool): Can post in the channel (channels only).
        can_edit_messages (bool): Can edit other users' posts in the channel
            (channels only).
        can_pin_messages (bool): Can pin messages (groups and supergroups).
        is_anonymous (bool): Stays anonymous: their messages in the group
            appear as sent by the group.
        can_manage_topics (bool): Can create, rename, close and reopen forum
            topics. Keyword-only, past Pyrogram 2.0.106.
        can_post_stories (bool): Can post stories for the chat. Keyword-only,
            past Pyrogram 2.0.106.
        can_edit_stories (bool): Can edit other users' stories of the chat.
            Keyword-only, past Pyrogram 2.0.106.
        can_delete_stories (bool): Can delete other users' stories of the
            chat. Keyword-only, past Pyrogram 2.0.106.
        can_manage_direct_messages (bool): Can manage the channel's direct
            messages and decline suggested posts (channels only).
            Keyword-only, new in oxigram, past Pyrogram 2.0.106.
        can_manage_tags (bool): Can edit the tags of regular members (groups
            and supergroups). Keyword-only, new in oxigram, past Pyrogram
            2.0.106.
        can_send_welcome_messages (bool): Can manage the chat's welcome
            messages, or send them, for bots. Keyword-only, new in oxigram,
            past Pyrogram 2.0.106.
    """

    # rights past Pyrogram 2.0.106 that travel only when granted, so code
    # written for Pyrogram sends what it did
    _GRANTED_ONLY = (
        "can_manage_direct_messages",
        "can_manage_tags",
        "can_send_welcome_messages",
    )

    def __init__(
        self,
        can_manage_chat: bool = True,
        can_delete_messages: bool = False,
        can_manage_video_chats: bool = False,
        can_restrict_members: bool = False,
        can_promote_members: bool = False,
        can_change_info: bool = False,
        can_invite_users: bool = False,
        can_post_messages: bool = False,
        can_edit_messages: bool = False,
        can_pin_messages: bool = False,
        is_anonymous: bool = False,
        *,
        can_manage_topics: bool = False,
        can_post_stories: bool = False,
        can_edit_stories: bool = False,
        can_delete_stories: bool = False,
        can_manage_direct_messages: bool = False,
        can_manage_tags: bool = False,
        can_send_welcome_messages: bool = False,
        **_extra: Any,
    ) -> None:
        self.can_manage_chat = can_manage_chat
        self.can_delete_messages = can_delete_messages
        self.can_manage_video_chats = can_manage_video_chats
        self.can_restrict_members = can_restrict_members
        self.can_promote_members = can_promote_members
        self.can_change_info = can_change_info
        self.can_invite_users = can_invite_users
        self.can_post_messages = can_post_messages
        self.can_edit_messages = can_edit_messages
        self.can_pin_messages = can_pin_messages
        self.is_anonymous = is_anonymous
        # past Pyrogram 2.0.106
        self.can_manage_topics = can_manage_topics
        self.can_post_stories = can_post_stories
        self.can_edit_stories = can_edit_stories
        self.can_delete_stories = can_delete_stories
        self.can_manage_direct_messages = can_manage_direct_messages
        self.can_manage_tags = can_manage_tags
        self.can_send_welcome_messages = can_send_welcome_messages
        self.__dict__.update(_extra)

    def _to_dict(self) -> dict[str, bool]:
        rights = {
            k: bool(getattr(self, k))
            for k in (
                "can_manage_chat",
                "can_delete_messages",
                "can_manage_video_chats",
                "can_restrict_members",
                "can_promote_members",
                "can_change_info",
                "can_invite_users",
                "can_post_messages",
                "can_edit_messages",
                "can_pin_messages",
                "is_anonymous",
                "can_manage_topics",
                "can_post_stories",
                "can_edit_stories",
                "can_delete_stories",
            )
        }
        for key in self._GRANTED_ONLY:
            if getattr(self, key, False):
                rights[key] = True
        return rights

    def __repr__(self) -> str:
        granted = [k for k, v in self._to_dict().items() if v]
        return f"ChatPrivileges({', '.join(granted)})"


class ChatPermissions(FromDict):
    """What a member is allowed to do in a chat.

    Pass one to :meth:`Client.restrict_chat_member` (or
    :meth:`Client.set_chat_permissions`) to set rights; chats and restricted
    members carry the rights they have. Of the positional rights, one left
    out (``None``) is not granted, so ``ChatPermissions()`` mutes. On
    received permissions every right is ``True`` or ``False``.

    Past Pyrogram 2.0.106, the keyword-only media kinds grant media one by
    one; a kind left out follows ``can_send_media_messages``.
    ``can_manage_topics``, ``can_react_to_messages`` and ``can_edit_tag`` are
    taken away only when given as ``False``, so code written for Pyrogram
    sends what it did.

    Attributes:
        can_send_messages (bool): Can send text messages.
        can_send_media_messages (bool): Can send media: photos, videos,
            audio, documents, video notes and voice notes.
        can_send_other_messages (bool): Can send stickers, animations, games
            and inline bot results. On received permissions, ``True`` when
            any of the four is allowed.
        can_send_polls (bool): Can send polls.
        can_add_web_page_previews (bool): Can add link previews to messages.
        can_change_info (bool): Can change the chat's title, photo and other
            settings.
        can_invite_users (bool): Can invite users to the chat.
        can_pin_messages (bool): Can pin messages.
        can_send_photos (bool): Can send photos. Keyword-only.
        can_send_videos (bool): Can send videos. Keyword-only.
        can_send_video_notes (bool): Can send video notes. Keyword-only.
        can_send_audios (bool): Can send audio files. Keyword-only.
        can_send_voice_notes (bool): Can send voice notes. Keyword-only.
        can_send_documents (bool): Can send documents. Keyword-only.
        can_manage_topics (bool): Can create forum topics. Keyword-only.
        can_react_to_messages (bool): Can react to messages. Keyword-only, new
            in oxigram, past Pyrogram 2.0.106.
        can_edit_tag (bool): Can edit their own tag. Keyword-only, new in
            oxigram, past Pyrogram 2.0.106.
    """

    def __init__(
        self,
        can_send_messages: bool | None = None,
        can_send_media_messages: bool | None = None,
        can_send_other_messages: bool | None = None,
        can_send_polls: bool | None = None,
        can_add_web_page_previews: bool | None = None,
        can_change_info: bool | None = None,
        can_invite_users: bool | None = None,
        can_pin_messages: bool | None = None,
        *,
        can_send_photos: bool | None = None,
        can_send_videos: bool | None = None,
        can_send_video_notes: bool | None = None,
        can_send_audios: bool | None = None,
        can_send_voice_notes: bool | None = None,
        can_send_documents: bool | None = None,
        can_manage_topics: bool | None = None,
        can_react_to_messages: bool | None = None,
        can_edit_tag: bool | None = None,
        **_extra: Any,
    ) -> None:
        self.can_send_messages = can_send_messages
        self.can_send_media_messages = can_send_media_messages
        self.can_send_other_messages = can_send_other_messages
        self.can_send_polls = can_send_polls
        self.can_add_web_page_previews = can_add_web_page_previews
        self.can_change_info = can_change_info
        self.can_invite_users = can_invite_users
        self.can_pin_messages = can_pin_messages
        self.can_send_photos = can_send_photos
        self.can_send_videos = can_send_videos
        self.can_send_video_notes = can_send_video_notes
        self.can_send_audios = can_send_audios
        self.can_send_voice_notes = can_send_voice_notes
        self.can_send_documents = can_send_documents
        self.can_manage_topics = can_manage_topics
        self.can_react_to_messages = can_react_to_messages
        self.can_edit_tag = can_edit_tag
        self.__dict__.update(_extra)

    # rights past Pyrogram 2.0.106; None (left out) travels as nothing
    _NEW_RIGHTS = (
        "can_send_photos",
        "can_send_videos",
        "can_send_video_notes",
        "can_send_audios",
        "can_send_voice_notes",
        "can_send_documents",
        "can_manage_topics",
        "can_react_to_messages",
        "can_edit_tag",
    )

    _RIGHTS = (
        "can_send_messages",
        "can_send_media_messages",
        "can_send_other_messages",
        "can_send_polls",
        "can_add_web_page_previews",
        "can_change_info",
        "can_invite_users",
        "can_pin_messages",
    )

    @classmethod
    def _from_dict(cls, data: dict[str, Any] | None) -> ChatPermissions | None:
        """Telegram's rights for a chat or member: every right is a bool
        (the core leaves out the ones not granted)."""
        if data is None:
            return None
        return cls(**{**dict.fromkeys(cls._RIGHTS, False), **data})

    def _to_dict(self) -> dict[str, bool]:
        rights = {k: bool(getattr(self, k)) for k in self._RIGHTS}
        for key in self._NEW_RIGHTS:
            value = getattr(self, key, None)
            if value is not None:
                rights[key] = bool(value)
        return rights

    def __repr__(self) -> str:
        granted = [k for k, v in self._to_dict().items() if v]
        return f"ChatPermissions({', '.join(granted)})"
