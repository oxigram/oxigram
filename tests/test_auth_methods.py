"""Sign-up, code resends, password recovery and the cloud-password
methods; the SRP proof is checked against the server's side of the
protocol."""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import os

import pytest
from conftest import NativeRecorder
from oxigram import Client, enums, raw, srp, types


def _client(**replies) -> tuple[Client, NativeRecorder]:
    app = Client("t_auth", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(value):
    """Await a coroutine; a method called outside a loop already ran
    synchronously (see `oxigram.sync`) and is its own result."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


USER = json.dumps({"v": 1, "id": 5, "first_name": "Ann", "is_self": True})


def test_auth_calls_map_onto_the_core():
    sent = json.dumps({"phone_code_hash": "H", "type": "sms", "next_type": "call", "timeout": 60})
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


# A 2048-bit odd modulus: the SRP identity holds for any modulus, so the
# check needs no real safe prime.
P = (1 << 2047) + 1234567
G = 3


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
    h_p_xor_h_g = bytes(x ^ y for x, y in zip(h(algo.p), h(G.to_bytes(256, "big"))))
    expected = h(h_p_xor_h_g, h(algo.salt1), h(algo.salt2), proof.A, g_b, k_b)
    assert expected == proof.M1

    # a wrong password proves nothing
    assert expected != srp.check_password(reply, "wrong").M1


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
            srp_B=(5).to_bytes(256, "big") if has_password else None,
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
