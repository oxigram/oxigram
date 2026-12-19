"""The raw TL escape hatch: serialization, deserialization, the lazy
class tree, and the import shims — everything but the wire itself (that is
``test_live_telegram.py``'s ``invoke``)."""

from __future__ import annotations

import struct

import oxigram.raw
import pyrogram.raw
from oxigram.raw import functions, types
from oxigram.raw.core import TLUnknown, read_object


def test_layer_is_reported():
    assert oxigram.raw.all.layer == 227
    assert pyrogram.raw.all.layer == 227


def test_ping_serializes_to_the_wire_bytes():
    assert functions.Ping(ping_id=0x1234).write() == struct.pack("<Iq", 0x7ABE77EC, 0x1234)


def test_flags_word_is_computed_from_set_parameters():
    peer = types.InputPeerUser(user_id=42, access_hash=-1)
    data = functions.messages.SendMessage(
        peer=peer, message="hi", random_id=7, no_webpage=True
    ).write()

    # messages.sendMessage#fef48f62, then the flags word: only
    # no_webpage (flags.1) is set.
    assert struct.unpack("<I", data[:4])[0] == 0xFEF48F62
    assert struct.unpack("<I", data[4:8])[0] == 0b10
    # and the round trip parses it back
    assert read_object(0xFEF48F62, data[4:]).message == "hi"


def test_false_true_flags_stay_clear():
    peer = types.InputPeerUser(user_id=42, access_hash=-1)
    data = functions.messages.SendMessage(
        peer=peer, message="hi", random_id=7, no_webpage=False, silent=False
    ).write()
    assert struct.unpack("<I", data[4:8])[0] == 0


def test_vectors_carry_their_constructor_id():
    data = functions.users.GetUsers(id=[types.InputUserSelf()]).write()
    assert struct.unpack("<I", data[:4])[0] == 0xD91A548
    assert struct.unpack("<I", data[4:8])[0] == 0x1CB5C415


def test_unknown_constructor_yields_a_placeholder():
    obj = read_object(0xDEADBEEF, b"\x01\x02")
    assert isinstance(obj, TLUnknown)
    assert obj.CONSTRUCTOR_ID == 0xDEADBEEF


def test_objects_round_trip():
    photo = types.Photo(
        has_stickers=False,
        id=5,
        access_hash=6,
        file_reference=b"ref",
        date=60,
        sizes=[types.PhotoSize(type="x", w=1280, h=720, size=8400)],
    )
    parsed = read_object(photo.CONSTRUCTOR_ID, photo.write()[4:])
    assert parsed.sizes[0].w == 1280
    assert parsed.sizes[0].type == "x"
    assert parsed.file_reference == b"ref"

    terms = types.help.TermsOfService(id=types.DataJSON(data='{"v":1}'), text="hello world")
    parsed = read_object(terms.CONSTRUCTOR_ID, terms.write()[4:])
    assert parsed.text == "hello world"
    assert parsed.id.data == '{"v":1}'


def test_unknown_parameters_are_rejected():
    import pytest

    with pytest.raises(TypeError):
        types.InputPeerUser(nope=1)


def test_dotted_imports_and_the_shims_share_one_class_tree():
    from hydrogram.raw.functions.messages import SendMessage as Hydro
    from oxigram.raw.functions.messages import SendMessage as Oxi
    from pyrogram.raw.functions.messages import SendMessage as Pyro

    assert Oxi is Pyro is Hydro
    assert Oxi is functions.messages.SendMessage


def test_the_bundled_schema_covers_the_layer():
    # a couple of constructors every layer has, with the ids the TL file pins
    assert types.Message.CONSTRUCTOR_ID == 0x7600B9D3
    assert functions.messages.SendMessage.CONSTRUCTOR_ID == 0xFEF48F62
    assert functions.Ping.CONSTRUCTOR_ID == 0x7ABE77EC  # from the mtproto schema
