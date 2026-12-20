"""`Client.get_fact_checks` — the fact checks of channel posts."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...types import FactCheck

if TYPE_CHECKING:
    from .. import Client


async def get_fact_checks(
    self: Client, chat_id: int | str, message_ids: list[int]
) -> list[FactCheck | None]:
    """Get the fact checks Telegram added to channel posts.

    Messages already carry theirs in :attr:`Message.fact_check`; this
    fetches them again, as for posts Telegram flagged as needing a check.
    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The channel: a numeric chat id or a username (with or without
            ``@``).
        message_ids: The ids of the posts.

    Returns:
        The posts' fact checks in the same order, ``None`` for a post without
        one.

    Example:
        ```python
        checks = await app.get_fact_checks("channel", [10, 11])
        print([check.text if check else None for check in checks])
        ```
    """
    payload = await self._call(
        self._require_client().get_fact_checks,
        await self._resolve_chat_id(chat_id),
        list(message_ids),
    )
    return [FactCheck._from_dict(self, data) for data in payload]
