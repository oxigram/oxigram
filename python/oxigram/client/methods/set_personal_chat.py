"""`Client.set_personal_chat` — show a channel on your profile."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_personal_chat(self: Client, chat_id: int | str | None = None) -> bool:
    """Show one of your public channels on your profile, or stop showing one.

    User accounts only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        chat_id: The channel: a numeric chat id or a username (with or
            without ``@``). ``None``, the default, removes the channel from
            your profile.

    Returns:
        ``True`` on success.

    Example:
        ```python
        await app.set_personal_chat("my_channel")
        ```
    """
    resolved = await self._resolve_chat_id(chat_id) if chat_id is not None else None
    return bool(await self._call(self._require_client().set_personal_chat, resolved))
