"""Telegram's two-step verification (https://core.telegram.org/api/srp) for
the cloud-password methods, over raw TL objects: the password hash a new
password is stored as, and the SRP proof of knowing the current one.

The math runs in the native core (``src/srp.rs``), which also checks the
server's numbers as the spec asks: a group that is not a 2048-bit safe prime
with a proper generator, or a ``g_b`` out of range, raises
:class:`~oxigram.errors.OxigramError` instead of producing a proof.
"""

from __future__ import annotations

from typing import Any

from . import bridge, errors


def _native_call(function: str, *args: Any) -> Any:
    native = bridge.load_native()
    try:
        return getattr(native, function)(*args)
    except native.OxigramError as e:
        raise errors.from_native(str(e)) from e


def password_hash(password: str, salt1: bytes, salt2: bytes) -> bytes:
    """The spec's ``PH2(password, salt1, salt2)``: salted SHA-256 rounds
    around 100 000 PBKDF2-HMAC-SHA512 iterations."""
    return _native_call("srp_password_hash", password, salt1, salt2)


def new_password_settings(algo: Any, password: str) -> tuple[Any, bytes]:
    """The algorithm (its ``salt1`` extended with 32 fresh random bytes, as
    the spec asks) and the verifier ``g^x mod p`` a new password is stored
    as."""
    algo.salt1, verifier = _native_call(
        "srp_new_password", password, algo.salt1, algo.salt2, algo.g, algo.p
    )
    return algo, verifier


def check_password(account_password: Any, password: str) -> Any:
    """The ``InputCheckPasswordSRP`` proving ``password`` against an
    ``account.Password`` reply."""
    from . import raw

    algo = account_password.current_algo
    g_a, m1 = _native_call(
        "srp_check_password",
        password,
        algo.salt1,
        algo.salt2,
        algo.g,
        algo.p,
        account_password.srp_B,
    )
    return raw.types.InputCheckPasswordSRP(srp_id=account_password.srp_id, A=g_a, M1=m1)
