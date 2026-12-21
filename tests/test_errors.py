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
        (_rpc_payload(400, "CHANNEL_PRIVATE"), errors.ChannelPrivate),
        (_rpc_payload(403, "CHAT_WRITE_FORBIDDEN"), errors.ChatWriteForbidden),
        (_rpc_payload(401, "AUTH_KEY_UNREGISTERED"), errors.AuthKeyUnregistered),
        (_rpc_payload(303, "USER_MIGRATE", 2), errors.UserMigrate),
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
    # grammers strips the number out of FLOOD_WAIT_36 into the value
    error = errors.from_native(_rpc_payload(420, "FLOOD_WAIT", 36))
    assert isinstance(error, errors.FloodWait)
    assert isinstance(error, errors.Flood)
    assert error.value == 36
    assert "36 seconds" in str(error)


def test_slowmode_wait():
    error = errors.from_native(_rpc_payload(420, "SLOWMODE_WAIT", 10))
    assert isinstance(error, errors.SlowmodeWait)
    assert isinstance(error, errors.Flood)


def test_ids_with_an_inner_number_match_their_class():
    error = errors.from_native(_rpc_payload(400, "FILE_PART_MISSING", 3))
    assert isinstance(error, errors.FilePartMissing)
    assert error.value == 3


@pytest.mark.parametrize(
    ("code", "name", "value", "cls"),
    [
        # As the core reports 2FA_CONFIRM_WAIT_604800, MD5_CHECKSUM_INVALID
        # and SHA256_HASH_INVALID: the digits inside the id are not a value.
        (420, "2FA_CONFIRM_WAIT", 604800, errors.TwoFaConfirmWait),
        (400, "MD5_CHECKSUM_INVALID", None, errors.Md5ChecksumInvalid),
        (400, "SHA256_HASH_INVALID", None, errors.Sha256HashInvalid),
        (420, "FLOOD_WAIT", 30, errors.FloodWait),
        (400, "PEER_ID_INVALID", None, errors.PeerIdInvalid),
    ],
)
def test_ids_with_digits_map_to_their_class(code, name, value, cls):
    error = errors.from_native(_rpc_payload(code, name, value))
    assert type(error) is cls
    assert error.value == value


def test_commonly_caught_errors_exist():
    for name in (
        "MessageNotModified",
        "UserIsBlocked",
        "PeerFlood",
        "MessageTooLong",
        "InputUserDeactivated",
        "MessageDeleteForbidden",
        "UserDeactivated",
    ):
        assert issubclass(getattr(errors, name), errors.RPCError), name


def test_error_text_names_the_id_and_the_request():
    payload = json.dumps(
        {"kind": "rpc", "code": 400, "name": "PEER_ID_INVALID", "rpc": "messages.SendMessage"}
    )
    error = errors.from_native(payload)
    assert str(error).startswith("Telegram says: [400 PEER_ID_INVALID]")
    assert str(error).endswith('(caused by "messages.SendMessage")')


def test_dropped_maps_to_connection_error():
    payload = json.dumps({"kind": "dropped", "message": "connection was closed"})
    assert isinstance(errors.from_native(payload), ConnectionError)


def test_core_fault_maps_to_oxigram_error():
    payload = json.dumps({"kind": "config", "message": "bad api id"})
    assert isinstance(errors.from_native(payload), errors.OxigramError)


def test_named_errors_are_catchable_as_their_family():
    try:
        raise errors.PeerIdInvalid(None, rpc_name="messages.SendMessage")
    except BadRequest:
        pass  # expected: PeerIdInvalid is a BadRequest

    try:
        raise errors.ChatWriteForbidden(None, rpc_name="messages.SendMessage")
    except errors.Forbidden:
        pass  # expected: ChatWriteForbidden is a Forbidden


@pytest.mark.parametrize(
    ("name", "family"),
    [
        # Telegram raises these under several codes; Pyrogram raises one class
        # for each, whatever the code, and so does oxigram.
        ("USER_IS_BLOCKED", errors.Forbidden),
        ("CHAT_ADMIN_REQUIRED", errors.Forbidden),
        ("CHANNEL_PRIVATE", errors.NotAcceptable),
        ("PHONE_NUMBER_INVALID", errors.NotAcceptable),
    ],
)
def test_ids_with_several_codes_raise_pyrogram_s_class(name, family):
    error = errors.from_native(_rpc_payload(400, name))
    assert isinstance(error, family)
    assert not isinstance(error, BadRequest)


@pytest.mark.parametrize(
    ("name", "cls"),
    [
        ("No workers running", errors.NoWorkersRunning),
        ("Timeout", errors.Timeout),
        ("ApiCallError", errors.ApiCallError),
    ],
)
def test_ids_that_are_not_screaming_snake_case(name, cls):
    error = errors.from_native(_rpc_payload(-503, name))
    assert type(error) is cls


def test_unknown_ids_render_like_pyrogram():
    payload = json.loads(_rpc_payload(-500, "SOMETHING_NEW", 5))
    payload["rpc"] = "messages.SendMessage"
    error = errors.from_native(json.dumps(payload))
    assert type(error) is errors.InternalServerError
    assert error.ID is None
    assert error.value == "[500 SOMETHING_NEW_5]"
    assert error.is_unknown and error.is_signed
    assert str(error) == (
        "Telegram says: [-500 Internal Server Error] - [500 SOMETHING_NEW_5]"
        ' (caused by "messages.SendMessage")'
    )
