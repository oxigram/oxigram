"""`Client.create_supergroup` — create a supergroup."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import Chat

if TYPE_CHECKING:
    from .. import Client


async def create_supergroup(self: Client, title: str, description: str = "") -> Chat:
    """Create a supergroup.

    User accounts only. You become its owner.

    Args:
        title: The supergroup's title.
        description: The supergroup's description.

    Returns:
        The new supergroup.

    Example:
        ```python
        group = await app.create_supergroup("oxigram users", "Questions and answers")
        ```
    """
    return self._chat(
        await self._call(self._require_client().create_channel, title, description, True)
    )
