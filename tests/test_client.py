"""Client behavior that needs no Telegram connection.

Everything else a Client does is MTProto and is tested live, against
Telegram's own servers, in ``test_live_telegram.py``.
"""

from __future__ import annotations

import asyncio

import pytest
from oxigram import Client


def test_missing_credentials_raise():
    app = Client("t_nocreds", api_id=None, api_hash=None, workers=1)

    async def main():
        with pytest.raises(ValueError):
            await app.start()

    asyncio.run(main())
