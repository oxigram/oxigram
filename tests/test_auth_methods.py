"""Sign-up, code resends, password recovery and the cloud-password
methods; the SRP proof is checked against the server's side of the
protocol."""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import os

import pytest
from conftest import NativeRecorder
from oxigram import Client, enums, errors, raw, srp, types


def _client(**replies) -> tuple[Client, NativeRecorder]:
    app = Client("t_auth", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(value):
    """Await a coroutine; a method called outside a loop already ran
    synchronously (see `oxigram.sync`) and is its own result."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


USER = {"v": 1, "id": 5, "first_name": "Ann", "is_self": True}


def test_auth_calls_map_onto_the_core():
    sent = {"phone_code_hash": "H", "type": "sms", "next_type": "call", "timeout": 60}
    app, native = _client(
        resend_code=sent,
        sign_up=USER,
        recover_password=USER,
        send_recovery_code="a***@x.com",
        accept_terms_of_service=True,
        sign_in_bot=USER,
    )
    code = run(app.resend_code("+1 555", "H"))
    assert code.type == enums.SentCodeType.SMS
    assert code.next_type == enums.NextCodeType.CALL
    assert native.last("resend_code").args == {"phone_number": "1555", "phone_code_hash": "H"}

    user = run(app.sign_up("+1555", "H", "Ann"))
    assert user.first_name == "Ann"
    assert native.last("sign_up").args == {
        "phone_number": "1555",
        "phone_code_hash": "H",
        "first_name": "Ann",
        "last_name": "",
    }
    assert run(app.recover_password("123")).id == 5
    assert run(app.send_recovery_code()) == "a***@x.com"
    assert run(app.accept_terms_of_service("tos")) is True
    assert run(app.sign_in_bot("1:AA")).id == 5


def test_sign_in_bot_on_a_signed_in_session_returns_the_current_bot():
    app, _ = _client(sign_in_bot=None, get_me=USER)
    assert run(app.sign_in_bot("1:AA")).id == 5


# Telegram's own group (the core skips the primality test for this p); any
# other group must pass a 2048-bit safe-prime test.
P = int(
    "c71caeb9c6b1c9048e6c522f70f13f73980d40238e3e21c14934d037563d930f"
    "48198a0aa7c14058229493d22530f4dbfa336f6e0ac925139543aed44cce7c37"
    "20fd51f69458705ac68cd4fe6b6b13abdc9746512969328454f18faf8c595f64"
    "2477fe96bb2a941d5bcd1d4ac8cc49880708fa9b378e3c4f3a9060bee67cf9a4"
    "a4a695811051907e162753b56b0f6b410dba74d8a84b2a14b3144e0ef1284754"
    "fd17ed950d5965b4b9dd46582db1178d169c6bc465b0d6ff9ca3928fef5b9ae4"
    "e418fc15e83ebea0f87fa9ff5eed70050ded2849f47bf959d956850ce929851f"
    "0d8115f635b105ee2e4e15d04b2454bf6f4fadf034b10403119cd8e3b92fcc5b",
    16,
)
G = 3
# A g_b inside the spec's safe range.
G_B = pow(G, 1 << 2000, P).to_bytes(256, "big")


def _algo():
    return raw.types.PasswordKdfAlgoSHA256SHA256PBKDF2HMACSHA512iter100000SHA256ModPow(
        salt1=b"s1" * 4, salt2=b"s2" * 4, g=G, p=P.to_bytes(256, "big")
    )


def test_the_srp_proof_matches_the_servers_key():
    password = "hunter2"
    algo = _algo()
    x = int.from_bytes(srp.password_hash(password, algo.salt1, algo.salt2), "big")
    v = pow(G, x, P)

    # The server's side: B = k*v + g^b, then its own key from A.
    def h(*parts):
        return hashlib.sha256(b"".join(parts)).digest()

    k = int.from_bytes(h(algo.p, G.to_bytes(256, "big")), "big")
    b = int.from_bytes(os.urandom(256), "big")
    g_b = ((k * v + pow(G, b, P)) % P).to_bytes(256, "big")
    reply = raw.types.account.Password(
        has_password=True,
        current_algo=algo,
        srp_B=g_b,
        srp_id=77,
        new_algo=_algo(),
        new_secure_algo=raw.types.SecurePasswordKdfAlgoUnknown(),
        secure_random=b"",
    )

    proof = srp.check_password(reply, password)
    assert proof.srp_id == 77
    g_a = int.from_bytes(proof.A, "big")
    u = int.from_bytes(h(proof.A, g_b), "big")
    s_b = pow(g_a * pow(v, u, P), b, P)
    k_b = h(s_b.to_bytes(256, "big"))
    h_p_xor_h_g = bytes(x ^ y for x, y in zip(h(algo.p), h(G.to_bytes(256, "big")), strict=True))
    expected = h(h_p_xor_h_g, h(algo.salt1), h(algo.salt2), proof.A, g_b, k_b)
    assert expected == proof.M1

    # a wrong password proves nothing
    assert expected != srp.check_password(reply, "wrong").M1


def _password_reply(algo=None, g_b=G_B):
    return raw.types.account.Password(
        has_password=True,
        current_algo=algo or _algo(),
        srp_B=g_b,
        srp_id=1,
        new_algo=_algo(),
        new_secure_algo=raw.types.SecurePasswordKdfAlgoUnknown(),
        secure_random=b"",
    )


def test_an_unsafe_group_or_g_b_proves_nothing():
    # not a safe prime
    bad_p = _algo()
    bad_p.p = ((1 << 2047) + 1234567).to_bytes(256, "big")
    # g = 2 needs p = 7 (mod 8); Telegram's p is 3
    bad_g = _algo()
    bad_g.g = 2
    for reply in (_password_reply(bad_p), _password_reply(bad_g)):
        with pytest.raises(errors.OxigramError, match="not a safe group"):
            srp.check_password(reply, "pw")
    with pytest.raises(errors.OxigramError, match="not a safe group"):
        srp.new_password_settings(bad_p, "pw")
    for g_b in ((5).to_bytes(256, "big"), P.to_bytes(256, "big")):
        with pytest.raises(errors.OxigramError, match="g_b is out of range"):
            srp.check_password(_password_reply(g_b=g_b), "pw")


def test_the_password_hash_follows_the_spec():
    def sh(data, salt):
        return hashlib.sha256(salt + data + salt).digest()

    ph1 = sh(sh(b"pw", b"a"), b"b")
    expected = sh(hashlib.pbkdf2_hmac("sha512", ph1, b"a", 100000), b"b")
    assert srp.password_hash("pw", b"a", b"b") == expected


class _Account:
    """Stands in for `invoke`: answers GetPassword, records the update."""

    def __init__(self, app, has_password):
        self.updates = []
        self.reply = raw.types.account.Password(
            has_password=has_password,
            current_algo=_algo() if has_password else None,
            srp_B=G_B if has_password else None,
            srp_id=1 if has_password else None,
            new_algo=_algo(),
            new_secure_algo=raw.types.SecurePasswordKdfAlgoUnknown(),
            secure_random=b"",
        )

        async def invoke(query):
            if isinstance(query, raw.functions.account.GetPassword):
                return self.reply
            self.updates.append(query)
            return True

        object.__setattr__(app, "invoke", invoke)


def test_enable_change_and_remove_the_cloud_password():
    app, _ = _client()
    account = _Account(app, has_password=False)
    assert run(app.enable_cloud_password("pw", hint="h", email="e@x")) is True
    (update,) = account.updates
    assert isinstance(update.password, raw.types.InputCheckPasswordEmpty)
    settings = update.new_settings
    assert (settings.hint, settings.email) == ("h", "e@x")
    # salt1 gained 32 random bytes, and the verifier is g^x mod p
    assert len(settings.new_algo.salt1) == 8 + 32
    x = int.from_bytes(
        srp.password_hash("pw", settings.new_algo.salt1, settings.new_algo.salt2), "big"
    )
    assert settings.new_password_hash == pow(G, x, P).to_bytes(256, "big")
    for method in (app.change_cloud_password, app.remove_cloud_password):
        with pytest.raises(ValueError, match="no cloud password"):
            run(method("pw", "new") if method == app.change_cloud_password else method("pw"))

    app, _ = _client()
    account = _Account(app, has_password=True)
    with pytest.raises(ValueError, match="already"):
        run(app.enable_cloud_password("pw"))
    run(app.change_cloud_password("pw", "new", "hint"))
    assert isinstance(account.updates[-1].password, raw.types.InputCheckPasswordSRP)
    run(app.remove_cloud_password("pw"))
    removed = account.updates[-1].new_settings
    assert isinstance(removed.new_algo, raw.types.PasswordKdfAlgoUnknown)
    assert removed.new_password_hash == b""
    assert types.User  # the module's types stay importable
