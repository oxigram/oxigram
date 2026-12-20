"""The audios on a user's profile, past Pyrogram 2.0.106."""

from __future__ import annotations

from typing import Any

from .media import Audio
from .object import Object


class UserProfileAudios(Object):
    """The audios a user shows on their profile, as
    :meth:`Client.get_user_profile_audios` returns them.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        total_count (int): How many audios the user's profile has in all.
        audios (list[Audio]): The audios asked for.
    """

    def __init__(self, *, total_count: int = 0, audios: list[Audio] | None = None) -> None:
        self.total_count = total_count
        self.audios = audios if audios is not None else []

    @classmethod
    def _parse(cls, data: dict[str, Any]) -> UserProfileAudios:
        return cls(
            total_count=data.get("total_count") or 0,
            audios=[Audio(**audio) for audio in data.get("audios") or ()],
        )


__all__ = ["UserProfileAudios"]
