from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any

from ..enums import UserStatus
from ..utils import timestamp_to_datetime
from ._from_dict import FromDict
from .formatted import Link
from .profile import ChatPhoto, EmojiStatus
from .profile import restrictions as _restrictions

if TYPE_CHECKING:
    from ..client import Client
    from .chat import Chat
    from .profile import Restriction


class User(FromDict):
    """A Telegram user (Pyrogram-compatible subset)."""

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
        **_extra: Any,
    ) -> None:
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
        self._client: Client | None = None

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
        """Move the chat with this user to the archive."""
        client, user_id = self._bound()
        return await client.archive_chats(user_id)

    async def unarchive(self) -> bool:
        """Move the chat with this user out of the archive."""
        client, user_id = self._bound()
        return await client.unarchive_chats(user_id)

    async def block(self) -> bool:
        """Block this user."""
        client, user_id = self._bound()
        return await client.block_user(user_id)

    async def unblock(self) -> bool:
        """Unblock this user."""
        client, user_id = self._bound()
        return await client.unblock_user(user_id)

    async def get_common_chats(self) -> list[Chat]:
        """The groups and channels the account shares with this user."""
        client, user_id = self._bound()
        return await client.get_common_chats(user_id)

    @property
    def name(self) -> str:
        """The user's display name (first + last)."""
        if not self.first_name:
            return self.last_name or ""
        if self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.first_name

    @property
    def mention(self) -> Link:
        """A mention of this user by first name, in the client's parse mode;
        call it for other text: ``user.mention("you")``."""
        return Link(
            f"tg://user?id={self.id}",
            self.first_name or "Deleted Account",
            self._client.parse_mode if self._client is not None else None,
        )

    def json(self) -> dict[str, Any]:
        """This user as a plain dict."""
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
