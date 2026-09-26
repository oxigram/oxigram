"""from_native maps native payloads onto the Pyrogram error hierarchy."""

from __future__ import annotations

import json

import pytest
from oxigram import errors
from oxigram.errors import BadRequest


def _rpc_payload(code, name, value=None):
    return json.dumps(
        {
            "kind": "rpc",
            "message": f"Telegram says: [{code} {name}]",
            "code": code,
            "name": name,
            "value": value,
        }
    )


@pytest.mark.parametrize(
    ("payload", "cls"),
    [
        (_rpc_payload(400, "USER_IS_BOT"), errors.UserIsBot),
        (_rpc_payload(400, "PEER_ID_INVALID"), errors.PeerIdInvalid),
        (_rpc_payload(400, "USER_ID_INVALID"), errors.UserIdInvalid),
        (_rpc_payload(400, "USERNAME_INVALID"), errors.UsernameInvalid),
        (_rpc_payload(400, "STICKERSET_INVALID"), errors.StickersetInvalid),
        (_rpc_payload(400, "USER_NOT_PARTICIPANT"), errors.UserNotParticipant),
        (_rpc_payload(403, "CHANNEL_PRIVATE"), errors.ChannelPrivate),
        (_rpc_payload(403, "CHAT_WRITE_FORBIDDEN"), errors.ChatWriteForbidden),
        (_rpc_payload(401, "AUTH_KEY_UNREGISTERED"), errors.AuthKeyUnregistered),
        (_rpc_payload(303, "USER_MIGRATE", "2"), errors.UserMigrate),
    ],
)
def test_known_names_map_to_their_class(payload, cls):
    assert isinstance(errors.from_native(payload), cls)


def test_unknown_400_is_still_a_bad_request():
    error = errors.from_native(_rpc_payload(400, "SOMETHING_NEW"))
    assert type(error) is BadRequest
    assert "SOMETHING_NEW" in str(error)


def test_unknown_code_is_unknown_error():
    error = errors.from_native(_rpc_payload(499, "WEIRD"))
    assert isinstance(error, errors.UnknownError)


def test_flood_wait_carries_the_value():
    error = errors.from_native(_rpc_payload(420, "FLOOD_WAIT_36", "36"))
    assert isinstance(error, errors.FloodWait)
    assert error.value == 36
    assert "36 seconds" in str(error)


def test_slowmode_wait():
    error = errors.from_native(_rpc_payload(420, "SLOWMODE_WAIT_10", "10"))
    assert isinstance(error, errors.SlowmodeWait)
    assert isinstance(error, errors.FloodWait)


def test_dropped_maps_to_connection_error():
    payload = json.dumps({"kind": "dropped", "message": "connection was closed"})
    assert isinstance(errors.from_native(payload), ConnectionError)


def test_core_fault_maps_to_oxigram_error():
    payload = json.dumps({"kind": "config", "message": "bad api id"})
    assert isinstance(errors.from_native(payload), errors.OxigramError)


def test_named_errors_are_catchable_as_their_family():
    try:
        raise errors.PeerIdInvalid(None, rpc_name="PEER_ID_INVALID")
    except BadRequest:
        pass  # expected: PeerIdInvalid is a BadRequest

    try:
        raise errors.ChannelPrivate(None, rpc_name="CHANNEL_PRIVATE")
    except errors.Forbidden:
        pass  # expected: ChannelPrivate is a Forbidden
