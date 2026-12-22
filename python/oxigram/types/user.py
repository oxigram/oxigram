from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..enums import UserStatus
from ..utils import timestamp_to_datetime
from ._from_dict import FromDict
from .formatted import Link
from .object import SparseObject
from .profile import ChatPhoto, EmojiStatus
from .profile import restrictions as _restrictions

if TYPE_CHECKING:
    from ..client import Client
    from .chat import Chat
    from .gifts import UniqueGiftColors
    from .profile import Restriction


class User(SparseObject, FromDict):
    """A Telegram user or bot.

    Users that come from updates and client methods are bound to the client
    that received them, so the bound methods (:meth:`block`,
    :meth:`archive`, ...) work. On a user that isn't bound they raise
    ``ConnectionError``.

    Attributes:
        id (int): The user's id.
        is_bot (bool): Whether the user is a bot.
        first_name (str): The user's first name. ``None`` for deleted
            accounts.
        last_name (str): The user's last name.
        username (str): The user's public username, without ``@``.
        is_self (bool): Whether this is the account itself.
        language_code (str): The language code of the user's Telegram app,
            when Telegram shares it.
        dc_id (int): The data center that stores the user's profile photo.
            ``None`` when the user has no photo.
        is_verified (bool): Whether Telegram verified the user.
        is_deleted (bool): Whether the account was deleted.
        status (UserStatus): When the user was last seen, as precisely as
            their privacy settings allow. ``None`` for bots.
        last_online_date (datetime): When the user was last online, with the
            ``OFFLINE`` status.
        next_offline_date (datetime): When the user's online status runs
            out, with the ``ONLINE`` status.
        is_contact (bool): Whether the user is in the account's contacts.
        is_mutual_contact (bool): Whether the user and the account have each
            other in their contacts.
        is_restricted (bool): Whether the user is restricted; see
            ``restrictions`` for why.
        is_scam (bool): Whether Telegram flagged the user as a scam.
        is_fake (bool): Whether Telegram flagged the user as impersonating
            someone.
        is_support (bool): Whether the user is official Telegram support.
        is_premium (bool): Whether the user has Telegram Premium.
        emoji_status (EmojiStatus): The custom emoji the user shows next to
            their name, if any.
        phone_number (str): The user's phone number, when the account can see
            it.
        photo (ChatPhoto): The user's current profile photo.
        restrictions (list[Restriction]): Why the user is restricted, and on
            which platforms. ``None`` when they aren't.
        added_to_attachment_menu (bool): ``True`` when the account added the bot
            to its attachment menu, ``None`` otherwise. New in oxigram, past
            Pyrogram 2.0.106.
        can_join_groups (bool): For a bot, whether it can be added to groups.
            ``None`` for users. New in oxigram, past Pyrogram 2.0.106.
        can_read_all_group_messages (bool): For a bot, whether its privacy mode
            is off, so it sees every message in groups. ``None`` for users. New
            in oxigram, past Pyrogram 2.0.106.
        supports_inline_queries (bool): For a bot, whether it answers inline
            queries. ``None`` for users. New in oxigram, past Pyrogram 2.0.106.
        can_connect_to_business (bool): For a bot, whether it can be connected
            to a Telegram Business account to manage it. ``None`` for users. New
            in oxigram, past Pyrogram 2.0.106.
        has_main_web_app (bool): For a bot, whether it has a main Web App.
            ``None`` for users. New in oxigram, past Pyrogram 2.0.106.
        has_topics_enabled (bool): For a bot, whether forum topics are on in
            private chats with it. ``None`` for users. New in oxigram, past
            Pyrogram 2.0.106.
        allows_users_to_create_topics (bool): For a bot, whether users may
            create and delete topics in private chats with it. ``None`` for
            users. New in oxigram, past Pyrogram 2.0.106.
        can_manage_bots (bool): For a bot, whether other bots can be created for
            it to control. ``None`` for users. New in oxigram, past Pyrogram
            2.0.106.
        supports_guest_queries (bool): For a bot, whether it answers guest
            queries from chats it isn't a member of. ``None`` for users. New in
            oxigram, past Pyrogram 2.0.106.
        supports_join_request_queries (bool): For a bot, whether it processes
            join request queries and can be assigned to do so. ``None`` for
            users. New in oxigram, past Pyrogram 2.0.106.
        inline_query_placeholder (str): For a bot in inline mode, the
            placeholder shown in the input field after its username; ``None``
            when it uses the default one, and for users. New in oxigram, past
            Pyrogram 2.0.106.
        needs_inline_query_location (bool): For a bot, whether it asks for the
            user's location with every inline query. ``None`` for users. New
            in oxigram, past Pyrogram 2.0.106.
        has_topic_sidebar (bool): For a bot, whether the topics of private
            chats with it are shown in a sidebar. ``None`` for users. New in
            oxigram, past Pyrogram 2.0.106.
        active_usernames (list[str]): Every active username of the user. New in
            oxigram, past Pyrogram 2.0.106.
        accent_color_id (int): The accent color of the user's name and of the
            backgrounds of their photo, reply headers and link previews: one of
            Telegram's accent colors. New in oxigram, past Pyrogram 2.0.106.
        background_custom_emoji_id (str): The custom emoji the user chose for
            their reply header and link preview backgrounds. New in oxigram,
            past Pyrogram 2.0.106.
        profile_accent_color_id (int): The accent color of the user's profile
            background. New in oxigram, past Pyrogram 2.0.106.
        profile_background_custom_emoji_id (str): The custom emoji the user
            chose for their profile background. New in oxigram, past Pyrogram
            2.0.106.
        unique_gift_colors (UniqueGiftColors): The colors of a unique gift the
            user wears for their name, replies and link previews. New in
            oxigram, past Pyrogram 2.0.106.
    """

    def __init__(
        self,
        id: int | None = None,
        is_bot: bool | None = None,
        first_name: str | None = None,
        last_name: str | None = None,
        username: str | None = None,
        is_self: bool | None = None,
        language_code: str | None = None,
        dc_id: int | None = None,
        is_verified: bool | None = None,
        is_deleted: bool | None = None,
        status: str | UserStatus | None = None,
        last_online_date: int | datetime | None = None,
        next_offline_date: int | datetime | None = None,
        is_contact: bool | None = None,
        is_mutual_contact: bool | None = None,
        is_restricted: bool | None = None,
        is_scam: bool | None = None,
        is_fake: bool | None = None,
        is_support: bool | None = None,
        is_premium: bool | None = None,
        emoji_status: dict[str, Any] | EmojiStatus | None = None,
        phone_number: str | None = None,
        photo: dict[str, Any] | ChatPhoto | None = None,
        restrictions: list[dict[str, Any]] | list[Restriction] | None = None,
        *,
        added_to_attachment_menu: bool | None = None,
        can_join_groups: bool | None = None,
        can_read_all_group_messages: bool | None = None,
        supports_inline_queries: bool | None = None,
        can_connect_to_business: bool | None = None,
        has_main_web_app: bool | None = None,
        has_topics_enabled: bool | None = None,
        allows_users_to_create_topics: bool | None = None,
        can_manage_bots: bool | None = None,
        supports_guest_queries: bool | None = None,
        supports_join_request_queries: bool | None = None,
        inline_query_placeholder: str | None = None,
        needs_inline_query_location: bool | None = None,
        has_topic_sidebar: bool | None = None,
        active_usernames: list[str] | None = None,
        accent_color_id: int | None = None,
        background_custom_emoji_id: str | None = None,
        profile_accent_color_id: int | None = None,
        profile_background_custom_emoji_id: str | None = None,
        unique_gift_colors: dict[str, Any] | UniqueGiftColors | None = None,
        client: Client | None = None,
        **_extra: Any,
    ) -> None:
        from .gifts import UniqueGiftColors

        self.id = id
        self.is_bot = is_bot
        self.first_name = first_name
        self.last_name = last_name
        self.username = username
        self.is_self = bool(is_self)
        self.language_code = language_code
        self.dc_id = dc_id
        self.is_verified = bool(is_verified)
        self.is_deleted = bool(is_deleted)
        self.status: UserStatus | None = UserStatus(status) if status is not None else None
        self.last_online_date = (
            timestamp_to_datetime(last_online_date)
            if isinstance(last_online_date, int)
            else last_online_date
        )
        self.next_offline_date = (
            timestamp_to_datetime(next_offline_date)
            if isinstance(next_offline_date, int)
            else next_offline_date
        )
        self.is_contact = is_contact
        self.is_mutual_contact = is_mutual_contact
        self.is_restricted = is_restricted
        self.is_scam = is_scam
        self.is_fake = is_fake
        self.is_support = is_support
        self.is_premium = is_premium
        self.emoji_status = (
            EmojiStatus(**emoji_status) if isinstance(emoji_status, dict) else emoji_status
        )
        self.phone_number = phone_number
        self.photo = ChatPhoto(**photo) if isinstance(photo, dict) else photo
        self.restrictions: list[Restriction] | None = (
            _restrictions(restrictions) if restrictions else None
        )
        # past Pyrogram 2.0.106: bot capabilities, usernames and colors
        self.added_to_attachment_menu = added_to_attachment_menu
        self.can_join_groups = can_join_groups
        self.can_read_all_group_messages = can_read_all_group_messages
        self.supports_inline_queries = supports_inline_queries
        self.can_connect_to_business = can_connect_to_business
        self.has_main_web_app = has_main_web_app
        self.has_topics_enabled = has_topics_enabled
        self.allows_users_to_create_topics = allows_users_to_create_topics
        self.can_manage_bots = can_manage_bots
        self.supports_guest_queries = supports_guest_queries
        self.supports_join_request_queries = supports_join_request_queries
        self.inline_query_placeholder = inline_query_placeholder
        self.needs_inline_query_location = needs_inline_query_location
        self.has_topic_sidebar = has_topic_sidebar
        self.active_usernames = active_usernames
        self.accent_color_id = accent_color_id
        self.background_custom_emoji_id = background_custom_emoji_id
        self.profile_accent_color_id = profile_accent_color_id
        self.profile_background_custom_emoji_id = profile_background_custom_emoji_id
        self.unique_gift_colors: UniqueGiftColors | None = (
            UniqueGiftColors._from_dict(unique_gift_colors)
            if isinstance(unique_gift_colors, dict)
            else unique_gift_colors
        )
        self._client: Client | None = None
        self._drop_defaults()
        if client is not None:
            self.bind(client)

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any] | None) -> User | None:
        """``_from_dict`` with the user bound to ``client``."""
        user = cls._from_dict(data)
        if user is not None:
            user._client = client
        return user

    def _bound(self) -> tuple[Client, int]:
        if self._client is None or self.id is None:
            raise ConnectionError("this User is not bound to a client")
        return self._client, self.id

    async def archive(self) -> bool:
        """Move the chat with this user to the archive: a shortcut for :meth:`Client.archive_chats`.

        Returns:
            ``True`` on success.
        """
        client, user_id = self._bound()
        return await client.archive_chats(user_id)

    async def unarchive(self) -> bool:
        """Move the chat with this user out of the archive: a shortcut for
        :meth:`Client.unarchive_chats`.

        Returns:
            ``True`` on success.
        """
        client, user_id = self._bound()
        return await client.unarchive_chats(user_id)

    async def block(self) -> bool:
        """Block this user: a shortcut for :meth:`Client.block_user`.

        Returns:
            ``True`` on success.

        Example:
            ```python
            await message.from_user.block()
            ```
        """
        client, user_id = self._bound()
        return await client.block_user(user_id)

    async def unblock(self) -> bool:
        """Unblock this user: a shortcut for :meth:`Client.unblock_user`.

        Returns:
            ``True`` on success.
        """
        client, user_id = self._bound()
        return await client.unblock_user(user_id)

    async def get_common_chats(self) -> list[Chat]:
        """Get the groups and channels the account shares with this user.

        A shortcut for :meth:`Client.get_common_chats`.

        Returns:
            The chats both the account and this user are in.

        Raises:
            ValueError: When this user's id isn't a user's (for instance, a
                ``User`` built by hand with a chat id).
        """
        client, user_id = self._bound()
        return await client.get_common_chats(user_id)

    @property
    def name(self) -> str:
        """The user's display name: the first and last name, either one alone, or ``""``."""
        if not self.first_name:
            return self.last_name or ""
        if self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name

    @property
    def mention(self) -> Link:
        """A link that mentions this user, with their first name as the text.

        It is an HTML link, or a Markdown one when the client's parse mode
        is :attr:`~oxigram.enums.ParseMode.MARKDOWN`, so it can go straight
        into a message. Call it for other text or another mode:
        ``user.mention("you")``, ``user.mention(style=ParseMode.MARKDOWN)``.
        Deleted accounts are mentioned as ``"Deleted Account"``.
        """
        return Link(
            f"tg://user?id={self.id}",
            self.first_name or "Deleted Account",
            self._client.parse_mode if self._client is not None else None,
        )

    def json(self) -> dict[str, Any]:
        """This user's basic fields as a plain dict.

        Returns:
            A dict with ``id``, ``is_bot``, ``first_name``, ``last_name``,
            ``username`` and ``language_code``, plus ``dc_id`` when it is
            known.
        """
        out: dict[str, Any] = {
            "id": self.id,
            "is_bot": self.is_bot,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "username": self.username,
            "language_code": self.language_code,
        }
        if self.dc_id is not None:
            out["dc_id"] = self.dc_id
        return out

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, first_name={self.first_name!r}, username={self.username!r})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, User) and self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)


User._declare_parameters()
