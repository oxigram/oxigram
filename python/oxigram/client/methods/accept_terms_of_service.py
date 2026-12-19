"""`Client.accept_terms_of_service` — accept the terms shown at sign-up."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .. import Client


async def accept_terms_of_service(self: Client, terms_of_service_id: str) -> bool:
    """Accept the :class:`TermsOfService` a sign-up presented, by id."""
    return bool(
        await self._call(self._require_client().accept_terms_of_service, terms_of_service_id)
    )
