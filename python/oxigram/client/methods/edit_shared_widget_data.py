"""`Client.edit_shared_widget_data` — change the public data of a shared widget."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def edit_shared_widget_data(
    self: Client, widget_id: str, public_data: str, *, cache_time: int | None = None
) -> bool:
    """Change the public data of a shared HTML widget the bot created, in
    every message with it.

    A shared widget can be changed at most once per second. Bots only. New
    in oxigram, past Pyrogram 2.0.106.

    Args:
        widget_id: The id of the shared widget
            (:attr:`~oxigram.types.Widget.id`).
        public_data: The widget's new public data, 0-1024 bytes; an empty
            string removes it.
        cache_time: How long clients may cache the data, in seconds: 5-3600.
            Left out, it stays as it is (30 seconds by default).

    Returns:
        ``True`` on success.

    Example:
        ```python
        import json

        await app.edit_shared_widget_data(widget.id, json.dumps({"votes": 12}), cache_time=10)
        ```
    """
    return bool(
        await self._call(
            self._require_client().edit_widget_data,
            int(widget_id),
            public_data,
            cache_time or None,
        )
    )
