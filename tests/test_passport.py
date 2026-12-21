"""Telegram Passport, past Pyrogram 2.0.106: the data a user shares
(``Message.passport_data``), downloading its files, reporting errors with
``set_passport_data_errors``, and what the shims see."""

from __future__ import annotations

import asyncio
import inspect
from datetime import datetime

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder, envelope
from oxigram import filters, types
from oxigram.enums import MessageServiceType
from oxigram.types import Message

SCAN = {
    "file_id": "SCAN_ID",
    "file_unique_id": "SCAN_UID",
    "file_size": 1200,
    "file_date": 1_700_000_000,
}
PASSPORT_DATA = {
    "data": [
        {
            "type": "passport",
            "data": "ZW5jcnlwdGVk",
            "phone_number": None,
            "email": None,
            "files": None,
            "front_side": SCAN,
            "reverse_side": None,
            "selfie": None,
            "translation": [SCAN],
            "hash": "+/8=",
        },
        {"type": "email", "email": "ann@example.com", "hash": "AQ=="},
    ],
    "credentials": {"data": "Y3JlZA==", "hash": "aA==", "secret": "cw=="},
}


def run(value):
    return asyncio.run(value) if inspect.iscoroutine(value) else value


def _client(cls=oxigram.Client, **replies):
    app = cls("t_passport", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies, default=True)
    object.__setattr__(app, "_client", native)
    return app, native


def message(cls=oxigram.Client):
    app = cls("t_passport", api_id=1, api_hash="h", workers=1)
    data = envelope("")["message"]
    data.update({"text": None, "service": "passport_data", "passport_data": PASSPORT_DATA})
    return app, Message._from_dict(app, data)


def test_messages_carry_the_shared_passport_data():
    app, msg = message()
    assert msg.service is MessageServiceType.PASSPORT_DATA
    assert asyncio.run(filters.passport_data(app, msg))
    passport, email = msg.passport_data.data
    assert isinstance(passport, types.EncryptedPassportElement)
    assert (passport.type, passport.data, passport.hash) == ("passport", "ZW5jcnlwdGVk", "+/8=")
    scan = passport.front_side
    assert isinstance(scan, types.PassportFile)
    assert (scan.file_id, scan.file_unique_id, scan.file_size) == ("SCAN_ID", "SCAN_UID", 1200)
    assert scan.file_date == datetime.fromtimestamp(1_700_000_000)
    assert passport.reverse_side is None and passport.files is None
    assert [file.file_id for file in passport.translation] == ["SCAN_ID"]
    assert (email.type, email.email, email.data) == ("email", "ann@example.com", None)
    credentials = msg.passport_data.credentials
    assert (credentials.data, credentials.hash, credentials.secret) == ("Y3JlZA==", "aA==", "cw==")


def test_the_shims_see_no_passport_service():
    _, msg = message(pyrogram.Client)
    assert msg.service is None


def test_passport_files_download_by_their_file_id(tmp_path):
    app, native = _client(download_media=str(tmp_path / "scan"))
    _, msg = message()
    run(app.download_media(msg.passport_data.data[0].front_side, str(tmp_path / "scan")))
    assert native.last("download_media")["file_id"] == "SCAN_ID"


def test_set_passport_data_errors_sends_every_error():
    app, native = _client()
    errors = [
        types.PassportElementErrorDataField("passport", "document_no", "AQ==", "Wrong number"),
        types.PassportElementErrorFrontSide("passport", "Ag==", "Blurry"),
        types.PassportElementErrorFiles("utility_bill", ["Aw==", "BA=="], "Too old"),
        types.PassportElementErrorUnspecified("email", "BQ==", "Use another"),
    ]
    assert run(app.set_passport_data_errors(5, errors)) is True
    call = native.last("set_passport_data_errors")
    assert call["user_id"] == 5
    assert call["errors"] == [
        {
            "source": "data",
            "type": "passport",
            "hashes": ["AQ=="],
            "field_name": "document_no",
            "message": "Wrong number",
        },
        {
            "source": "front_side",
            "type": "passport",
            "hashes": ["Ag=="],
            "field_name": "",
            "message": "Blurry",
        },
        {
            "source": "files",
            "type": "utility_bill",
            "hashes": ["Aw==", "BA=="],
            "field_name": "",
            "message": "Too old",
        },
        {
            "source": "unspecified",
            "type": "email",
            "hashes": ["BQ=="],
            "field_name": "",
            "message": "Use another",
        },
    ]


@pytest.mark.parametrize(
    ("cls", "source"),
    [
        (types.PassportElementErrorReverseSide, "reverse_side"),
        (types.PassportElementErrorSelfie, "selfie"),
        (types.PassportElementErrorFile, "file"),
        (types.PassportElementErrorTranslationFile, "translation_file"),
    ],
)
def test_single_file_errors_name_their_source(cls, source):
    error = cls("identity_card", "AQ==", "Fix it")
    assert error._write()["source"] == source
    assert error._write()["hashes"] == ["AQ=="]
    files = types.PassportElementErrorTranslationFiles("passport", ["AQ=="], "x")
    assert files._write()["source"] == "translation_files"
