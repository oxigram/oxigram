"""`Client.set_profile_widget_data` — change the public data of the bot's profile widget."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def set_profile_widget_data(
    self: Client, public_data: str, cache_time: int | None = None
) -> bool:
    """Change the data the bot's profile widget shows everyone.

    The profile widget is the HTML page a bot can show instead of its
    profile (:class:`~oxigram.types.BotProfileWidget`). The Bot API has no
    such method yet. Bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        public_data: The widget's new public data.
        cache_time: How long clients may cache the data, in seconds: 5-3600.
            Left out, it stays as it is (30 seconds by default).

    Returns:
        ``True`` on success.

    Example:
        ```python
        import json

        await app.set_profile_widget_data(json.dumps({"price": 42}), cache_time=60)
        ```
    """
    return bool(
        await self._call(
            self._require_client().edit_profile_widget_data, public_data, cache_time or None
        )
    )
