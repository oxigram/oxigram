"""`Client.set_privacy` — replace the rules of one privacy setting."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...enums import PrivacyKey
from ...types import PrivacyRule

if TYPE_CHECKING:
    from .. import Client


async def set_privacy(
    self: Client, key: PrivacyKey, rules: PrivacyRule | list[PrivacyRule]
) -> list[PrivacyRule]:
    """Replace the rules of one of your privacy settings.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        key: The privacy setting.
        rules: The new rules, in the order they are checked: the first that
            matches a user decides. A user no rule matches is disallowed.

    Returns:
        The rules as Telegram saved them.

    Example:
        ```python
        from oxigram import enums
        from oxigram.types import (
            PrivacyRuleAllowContacts,
            PrivacyRuleAllowUsers,
            PrivacyRuleDisallowAll,
        )

        await app.set_privacy(
            enums.PrivacyKey.STATUS_TIMESTAMP,
            [
                PrivacyRuleAllowUsers(user_ids=["durov"]),
                PrivacyRuleAllowContacts(),
                PrivacyRuleDisallowAll(),
            ],
        )
        ```
    """
    if isinstance(rules, PrivacyRule):
        rules = [rules]
    payload = await self._call(
        self._require_client().set_privacy,
        PrivacyKey(key).value,
        [await rule._to_dict(self) for rule in rules],
    )
    return [PrivacyRule._parse(data) for data in payload]
