"""How `Message._from_dict` reads a schema message: a key that is missing and
one that is ``None`` mean the same, as the core leaves the nulls out."""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from conftest import envelope
from oxigram.types import Message
from oxigram.types.external_reply import MEDIA_FIELDS
from oxigram.types.message import _FIELD_PARSERS, _FLAG_FIELDS, _PLAIN_FIELDS


def _without_nulls(message):
    sparse = {key: value for key, value in message.items() if value is not None}
    for key in ("chat", "from_user", "sender_chat"):
        if key in sparse:
            sparse[key] = {name: value for name, value in sparse[key].items() if value is not None}
    return sparse


@pytest.mark.parametrize("legacy", [False, True])
@pytest.mark.parametrize(
    "fields",
    [
        {},
        {"text": None, "caption": "hey", "media": "photo", "photo": {"file_id": "f"}},
        {"text": None, "caption": "hey", "media": "live_photo"},
        {"sender_chat": {"id": -1005, "type": "channel", "title": "News", "username": None}},
        {"text": None, "service": "pinned_message", "service_message": True},
        {"entities": [{"type": "bold", "offset": 0, "length": 2, "url": None}]},
    ],
)
def test_a_missing_key_reads_as_a_null_one(fields, legacy):
    client = SimpleNamespace(_legacy=legacy)
    nulls = dict.fromkeys(_PLAIN_FIELDS | _FIELD_PARSERS.keys() | MEDIA_FIELDS)
    message = {**nulls, **envelope("hello")["message"], **fields}
    full = Message._from_dict(client, message)
    sparse = Message._from_dict(client, _without_nulls(message))
    assert str(full) == str(sparse)
    assert vars(full).keys() == vars(sparse).keys()
    assert full.outgoing is False
    assert full.has_media_spoiler is False


def test_each_key_is_read_one_way_into_a_declared_attribute():
    tables = [_PLAIN_FIELDS, _FIELD_PARSERS.keys(), MEDIA_FIELDS, set(_FLAG_FIELDS)]
    keys = set().union(*tables)
    assert len(keys) == sum(map(len, tables))
    assert keys <= Message._defaults.keys()
