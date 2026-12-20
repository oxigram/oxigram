"""The profile parts users and chats share: the photo, restriction
reasons and the emoji status."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..utils import datetime_to_timestamp, timestamp_to_datetime
from ._from_dict import FromDict


class ChatPhoto(FromDict):
    """A user's or chat's current profile photo, in two sizes.

    The file ids only work for downloading (:meth:`Client.download_media`),
    and only while this is still the current photo.

    Attributes:
        small_file_id (str): The file id of the small version.
        small_photo_unique_id (str): The photo's unique id, the same across
            clients and over time; it can't be used to download. Both sizes
            share it.
        big_file_id (str): The file id of the big version.
        big_photo_unique_id (str): The photo's unique id, the same as
            ``small_photo_unique_id``.

    Example:
        ```python
        chat = await app.get_chat(chat_id)
        if chat.photo:
            await app.download_media(chat.photo.big_file_id)
        ```
    """

    def __init__(
        self,
        *,
        small_file_id: str,
        small_photo_unique_id: str,
        big_file_id: str,
        big_photo_unique_id: str,
        **_extra: Any,
    ) -> None:
        self.small_file_id = small_file_id
        self.small_photo_unique_id = small_photo_unique_id
        self.big_file_id = big_file_id
        self.big_photo_unique_id = big_photo_unique_id

    def __repr__(self) -> str:
        return f"ChatPhoto(big_file_id={self.big_file_id!r})"


class Restriction(FromDict):
    """Why a user or chat is restricted, and on which platforms.

    Attributes:
        platform (str): The platform the restriction applies to, such as
            ``"all"``, ``"ios"`` or ``"android"``.
        reason (str): A short code for the reason.
        text (str): The explanation Telegram shows to users.
    """

    def __init__(self, *, platform: str, reason: str, text: str, **_extra: Any) -> None:
        self.platform = platform
        self.reason = reason
        self.text = text

    def __repr__(self) -> str:
        return f"Restriction(platform={self.platform!r}, reason={self.reason!r})"


class EmojiStatus(FromDict):
    """A premium user's emoji status: a custom emoji shown next to their name.

    Attributes:
        custom_emoji_id (int): The id of the custom emoji.
        until_date (datetime): When the status expires, if it does.
    """

    def __init__(
        self,
        *,
        custom_emoji_id: int,
        until_date: int | datetime | None = None,
        **_extra: Any,
    ) -> None:
        self.custom_emoji_id = custom_emoji_id
        self.until_date = (
            timestamp_to_datetime(until_date) if isinstance(until_date, int) else until_date
        )

    def _to_dict(self) -> dict[str, Any]:
        until = self.until_date
        return {
            "custom_emoji_id": self.custom_emoji_id,
            "until_date": datetime_to_timestamp(until),
        }

    def __repr__(self) -> str:
        return f"EmojiStatus(custom_emoji_id={self.custom_emoji_id!r})"


def restrictions(
    data: list[dict[str, Any]] | list[Restriction] | None,
) -> list[Restriction] | None:
    """Restriction dicts as Restriction objects (``None`` for none)."""
    if not data:
        return None
    return [item if isinstance(item, Restriction) else Restriction(**item) for item in data]
