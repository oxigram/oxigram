"""The invoice description shared by `Client.send_invoice` and
`Client.create_invoice_link`."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ...types import LabeledPrice


def _invoice(
    title: str,
    description: str,
    payload: str | bytes,
    currency: str,
    prices: list[LabeledPrice],
    **fields: Any,
) -> dict[str, Any]:
    """An invoice as the native core takes it: the Bot API's field names,
    the ones left out not sent at all."""
    invoice: dict[str, Any] = {
        "title": title,
        "description": description,
        "payload": payload.decode() if isinstance(payload, bytes) else payload,
        "currency": currency,
        "prices": [price._to_native() for price in prices],
    }
    for key, value in fields.items():
        if value is None or value is False:
            continue
        if key == "suggested_tip_amounts":
            value = [int(amount) for amount in value]
        invoice[key] = value
    return invoice
