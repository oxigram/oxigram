"""`Client.set_passport_data_errors` — report errors in Passport data (bot-only)."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable

    from ...types import PassportElementError
    from .. import Client


async def set_passport_data_errors(
    self: Client, user_id: int | str, errors: Iterable[PassportElementError]
) -> bool:
    """Tell a user that some of the Telegram Passport data they shared is
    wrong.

    The user can't share the data again until they fix every error in it.
    Each error goes away when the user changes the part it is about. For
    bots only. New in oxigram, past Pyrogram 2.0.106.

    Args:
        user_id: The user who shared the data: a numeric user id or a
            username (with or without ``@``).
        errors: The errors, one
            :class:`~oxigram.types.PassportElementError` subclass instance
            each, such as a
            :class:`~oxigram.types.PassportElementErrorDataField`.

    Returns:
        ``True`` on success.

    Example:
        ```python
        from oxigram.types import PassportElementErrorFrontSide

        @app.on_message(filters.passport_data)
        async def check(client, message):
            ...  # decrypt message.passport_data, find a blurry scan
            await app.set_passport_data_errors(
                message.from_user.id,
                [PassportElementErrorFrontSide("passport", file_hash, "The scan is blurry")],
            )
        ```
    """
    resolved = await self._resolve_chat_id(user_id)
    await self._call(
        self._require_client().set_passport_data_errors,
        resolved,
        [error._write() for error in errors],
    )
    return True
