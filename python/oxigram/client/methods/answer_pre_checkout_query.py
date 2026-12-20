"""`Client.answer_pre_checkout_query` — let a payment go through, or refuse it."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def answer_pre_checkout_query(
    self: Client,
    pre_checkout_query_id: str,
    ok: bool,
    error_message: str | None = None,
) -> bool:
    """Answer a pre-checkout query: let the payment go through, or refuse it.

    For bots. Telegram asks before charging the user, and the bot must answer
    within 10 seconds or the payment is canceled.
    :meth:`PreCheckoutQuery.answer <oxigram.types.PreCheckoutQuery.answer>` is
    a shortcut for this method. New in oxigram (not in Pyrogram 2.0.106).

    Args:
        pre_checkout_query_id: The id of the query to answer, from
            :attr:`~oxigram.types.PreCheckoutQuery.id`.
        ok: ``True`` to go on with the payment, ``False`` to refuse it.
        error_message: Why the payment was refused, shown to the user, such as
            "the item just sold out"; required when ``ok`` is ``False``.

    Returns:
        ``True`` on success.

    Example:
        ```python
        @app.on_pre_checkout_query()
        async def checkout(client, query):
            await client.answer_pre_checkout_query(query.id, True)
        ```
    """
    return await self._call(
        self._require_client().answer_pre_checkout_query,
        int(pre_checkout_query_id),
        ok,
        error_message,
    )
