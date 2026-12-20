"""`Client.get_privacy` — the rules of one privacy setting."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...enums import PrivacyKey
from ...types import PrivacyRule

if TYPE_CHECKING:
    from .. import Client


async def get_privacy(self: Client, key: PrivacyKey) -> list[PrivacyRule]:
    """Get the rules of one of your privacy settings.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        key: The privacy setting.

    Returns:
        Its rules, in the order they are checked: the first that matches a
        user decides.

    Example:
        ```python
        from oxigram import enums

        for rule in await app.get_privacy(enums.PrivacyKey.PHONE_NUMBER):
            print(rule.type)
        ```
    """
    payload = await self._call(self._require_client().get_privacy, PrivacyKey(key).value)
    return [PrivacyRule._parse(data) for data in payload]
