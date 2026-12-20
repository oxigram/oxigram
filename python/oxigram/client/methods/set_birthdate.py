"""`Client.set_birthdate` — set or remove your account's birthday."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ...types import Birthdate
    from .. import Client


async def set_birthdate(self: Client, birthdate: Birthdate | None = None) -> bool:
    """Set or remove the birthday shown on your profile.

    Who sees it follows your birthday privacy setting (see
    :meth:`Client.set_privacy`). User accounts only. New in oxigram, past
    Pyrogram 2.0.106.

    Args:
        birthdate: The date of birth; its ``year`` may be left out. ``None``,
            the default, removes it.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import Birthdate

        await app.set_birthdate(Birthdate(day=1, month=4, year=1990))

        await app.set_birthdate()  # remove it
        ```
    """
    if birthdate is None:
        return bool(await self._call(self._require_client().set_birthdate))
    return bool(
        await self._call(
            self._require_client().set_birthdate, birthdate.day, birthdate.month, birthdate.year
        )
    )
