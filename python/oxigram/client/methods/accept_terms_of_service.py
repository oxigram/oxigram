"""`Client.accept_terms_of_service` — accept the terms shown at sign-up."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def accept_terms_of_service(self: Client, terms_of_service_id: str) -> bool:
    """Accept Telegram's terms of service.

    Use it after :meth:`Client.sign_up`, with the id of the
    :class:`~oxigram.types.TermsOfService` that :meth:`Client.sign_in`
    returned.

    Args:
        terms_of_service_id: The terms' ``id``.

    Returns:
        ``True`` on success.

    Example:
        ```python
        terms = await app.sign_in(phone_number, sent.phone_code_hash, code)
        await app.sign_up(phone_number, sent.phone_code_hash, "Alice")
        await app.accept_terms_of_service(terms.id)
        ```
    """
    return bool(
        await self._call(self._require_client().accept_terms_of_service, terms_of_service_id)
    )
