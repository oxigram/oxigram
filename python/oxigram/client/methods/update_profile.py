"""`Client.update_profile` — change the account's name and bio."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def update_profile(
    self: Client,
    first_name: str | None = None,
    last_name: str | None = None,
    bio: str | None = None,
) -> bool:
    """Change your account's name or bio.

    Only the fields you pass change; the ones left out keep their value.

    Args:
        first_name: The new first name.
        last_name: The new last name.
        bio: The new bio, the text shown in your profile's "About" section.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.update_profile(first_name="Ada", last_name="Lovelace")

        await app.update_profile(bio="Writing bots with oxigram")
        ```
    """
    await self._call(self._require_client().update_profile, first_name, last_name, bio)
    return True
