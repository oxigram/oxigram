"""`Client.delete_saved_history` — delete the Saved Messages from one chat."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from ...utils import datetime_to_timestamp

if TYPE_CHECKING:
    from .. import Client


async def delete_saved_history(
    self: Client,
    chat_id: int | str,
    *,
    min_date: datetime | None = None,
    max_date: datetime | None = None,
) -> bool:
    """Delete the messages in your Saved Messages that came from one chat.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The chat the messages were forwarded from: a numeric chat id,
            a username (with or without ``@``), or ``"me"`` / ``"self"`` for
            the messages you saved yourself.
        min_date: Only delete the messages sent at this date or later.
        max_date: Only delete the messages sent at this date or earlier.

    Returns:
        ``True`` when messages were deleted, ``False`` when there were none.

    Example:
        ```python
        await app.delete_saved_history("durov")
        ```
    """
    return bool(
        await self._call(
            self._require_client().delete_saved_history,
            await self._resolve_chat_id(chat_id),
            datetime_to_timestamp(min_date),
            datetime_to_timestamp(max_date),
        )
    )
