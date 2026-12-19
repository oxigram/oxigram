"""Telegram's two-step verification math (https://core.telegram.org/api/srp)
for the cloud-password methods: the password hash a new password is stored
as, and the SRP proof of knowing the current one."""

from __future__ import annotations

import hashlib
import os
from typing import Any

# Every SRP number goes over the wire as 256 big-endian bytes.
_SIZE = 256


def _h(*parts: bytes) -> bytes:
    return hashlib.sha256(b"".join(parts)).digest()


def _int(data: bytes) -> int:
    return int.from_bytes(data, "big")


def _bytes(number: int) -> bytes:
    return number.to_bytes(_SIZE, "big")


def password_hash(password: str, salt1: bytes, salt2: bytes) -> bytes:
    """The spec's ``PH2(password, salt1, salt2)``: salted SHA-256 rounds
    around 100 000 PBKDF2-HMAC-SHA512 iterations."""

    def salted(data: bytes, salt: bytes) -> bytes:
        return _h(salt, data, salt)

    ph1 = salted(salted(password.encode(), salt1), salt2)
    return salted(hashlib.pbkdf2_hmac("sha512", ph1, salt1, 100000), salt2)


def new_password_settings(algo: Any, password: str) -> tuple[Any, bytes]:
    """The algorithm (its ``salt1`` extended with 32 fresh random bytes, as
    the spec asks) and the verifier ``g^x mod p`` a new password is stored
    as."""
    algo.salt1 = algo.salt1 + os.urandom(32)
    x = _int(password_hash(password, algo.salt1, algo.salt2))
    return algo, _bytes(pow(algo.g, x, _int(algo.p)))


def check_password(account_password: Any, password: str) -> Any:
    """The ``InputCheckPasswordSRP`` proving ``password`` against an
    ``account.Password`` reply."""
    from . import raw

    algo = account_password.current_algo
    p = _int(algo.p)
    g = algo.g
    g_bytes = _bytes(g)
    g_b_bytes = account_password.srp_B
    g_b = _int(g_b_bytes)

    x = _int(password_hash(password, algo.salt1, algo.salt2))
    v = pow(g, x, p)
    k = _int(_h(algo.p, g_bytes))

    a = _int(os.urandom(_SIZE))
    g_a_bytes = _bytes(pow(g, a, p))
    u = _int(_h(g_a_bytes, g_b_bytes))

    t = (g_b - k * v) % p
    s_a = pow(t, a + u * x, p)
    k_a = _h(_bytes(s_a))

    h_p_xor_h_g = bytes(left ^ right for left, right in zip(_h(algo.p), _h(g_bytes)))
    m1 = _h(h_p_xor_h_g, _h(algo.salt1), _h(algo.salt2), g_a_bytes, g_b_bytes, k_a)
    return raw.types.InputCheckPasswordSRP(srp_id=account_password.srp_id, A=g_a_bytes, M1=m1)
