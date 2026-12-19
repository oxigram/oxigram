"""`Client._authorize` — the interactive login console flow (Pyrogram's `authorize()`)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from ... import errors
from ...types import User
from ..base import ainput

if TYPE_CHECKING:
    from .. import Client


async def _authorize(self: Client) -> User:
    """The interactive login console flow, Pyrogram's ``authorize()``:
    phone number or bot token, then the code (and the 2FA password,
    hidden, or its recovery code)."""
    while True:
        value = await ainput("Enter phone number or bot token: ")
        if not value:
            continue
        if ":" in value:
            payload = await self._call(self._require_client().sign_in_bot, value)
            if payload is None:  # the session is already signed in
                return await self.get_me()
            user = User._from_dict(json.loads(payload))
            assert user is not None
            return user

        try:
            self.phone_number = value
            sent_code = await self.send_code(value)
        except errors.RPCError as e:
            print(e.MESSAGE or e)
            self.phone_number = None
            continue
        break

    print(f"The confirmation code has been sent via {sent_code.type}")

    phone = self.phone_number
    assert phone is not None
    assert sent_code.phone_code_hash is not None
    while True:
        phone_code = await ainput("Enter confirmation code: ")
        if not phone_code:
            continue
        try:
            self.phone_code = phone_code
            signed_in = await self.sign_in(phone, sent_code.phone_code_hash, phone_code)
        except errors.SessionPasswordNeeded:
            print("The two-step verification is enabled and a password is required")
            while True:
                hint = await self.get_password_hint()
                if hint:
                    print(f"Password hint: {hint}")
                password = await ainput("Enter password (empty to recover): ", hide=True)
                if not password:
                    confirm = await ainput("Confirm password recovery (y/n): ")
                    if confirm.lower() != "y":
                        continue
                    print("Password recovery is not supported by this flow yet")
                    continue
                try:
                    return await self.check_password(password)
                except errors.RPCError as e:
                    print(e.MESSAGE or e)
                    continue
        except errors.RPCError as e:
            print(e.MESSAGE or e)
            continue

        if isinstance(signed_in, User):
            return signed_in
        # sign-up required — a third-party client cannot register
        raise errors.OxigramError(
            "this account does not exist yet; sign up with an official "
            "Telegram client first (Pyrogram's sign_up is out of scope)"
        )
