"""The raw TL escape hatch: serialization, deserialization, the lazy
class tree, and the import shims — everything but the wire itself (that is
``test_live_telegram.py``'s ``invoke``)."""

from __future__ import annotations

import struct
import sys

import oxigram.raw
import pyrogram.raw
import pytest
from oxigram.raw import functions, types
from oxigram.raw.core import TLUnknown, read_object


def test_layer_is_reported():
    assert oxigram.raw.all.layer == 237
    assert pyrogram.raw.all.layer == 237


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
    assert obj.ID == 0xDEADBEEF
    assert obj.write() == struct.pack("<I", 0xDEADBEEF) + b"\x01\x02"


def test_objects_round_trip():
    photo = types.Photo(
        has_stickers=False,
        id=5,
        access_hash=6,
        file_reference=b"ref",
        date=60,
        dc_id=2,
        sizes=[types.PhotoSize(type="x", w=1280, h=720, size=8400)],
    )
    parsed = read_object(photo.ID, photo.write()[4:])
    assert parsed.sizes[0].w == 1280
    assert parsed.sizes[0].type == "x"
    assert parsed.file_reference == b"ref"

    terms = types.help.TermsOfService(
        id=types.DataJSON(data='{"v":1}'), text="hello world", entities=[]
    )
    parsed = read_object(terms.ID, terms.write()[4:])
    assert parsed.text == "hello world"
    assert parsed.id.data == '{"v":1}'


def test_unknown_parameters_are_rejected():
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
    assert types.Message.ID == 0x7600B9D3
    assert functions.messages.SendMessage.ID == 0xFEF48F62
    assert functions.Ping.ID == 0x7ABE77EC  # from the mtproto schema


def test_qualname_and_module_name_the_namespace():
    send = functions.messages.SendMessage
    assert send.QUALNAME == "functions.messages.SendMessage"
    assert send.__module__ == "oxigram.raw.functions.messages"
    assert send.__qualname__ == "SendMessage"

    assert functions.Ping.QUALNAME == "functions.Ping"
    assert functions.Ping.__module__ == "oxigram.raw.functions"
    assert types.InputPeerUser.QUALNAME == "types.InputPeerUser"
    assert types.InputPeerUser.__module__ == "oxigram.raw.types"
    assert types.help.TermsOfService.QUALNAME == "types.help.TermsOfService"
    assert types.help.TermsOfService.__module__ == "oxigram.raw.types.help"

    # the module path resolves back to the class
    module = sys.modules[send.__module__]
    assert getattr(module, send.__qualname__) is send


def test_type_namespaces_are_importable_under_every_prefix():
    import hydrogram.raw.types.messages as hydro
    import oxigram.raw.types.messages as oxi
    import pyrogram.raw.types.messages as pyro
    from pyrogram.raw.types.messages import Messages

    assert oxi.Messages is pyro.Messages is hydro.Messages is Messages
    assert Messages.QUALNAME == "types.messages.Messages"


def test_namespace_modules_are_cached():
    assert types.messages is types.messages
    assert functions.messages is functions.messages
    assert types.messages is sys.modules["oxigram.raw.types.messages"]
    assert pyrogram.raw.functions.messages is sys.modules["pyrogram.raw.functions.messages"]


def test_class_lookup_does_not_rescan_the_schema(monkeypatch):
    from oxigram.raw import core

    functions.messages.SendMessage  # noqa: B018 - warm the namespace map

    def fail() -> None:
        raise AssertionError("the schema index was rescanned")

    monkeypatch.setattr(core, "_index", fail)
    assert functions.messages.GetHistory.QUALNAME == "functions.messages.GetHistory"
    assert types.InputPeerChannel.QUALNAME == "types.InputPeerChannel"
    assert "SendMessage" in dir(functions.messages)


def test_missing_required_parameters_raise_at_construction():
    with pytest.raises(TypeError, match="access_hash"):
        types.InputPeerUser(user_id=42)
    with pytest.raises(TypeError, match=r"peer.*message.*random_id"):
        functions.messages.SendMessage()

    # optional (flag) parameters may be left out
    functions.contacts.ResolveUsername(username="durov")


def test_write_never_zero_fills_a_required_parameter():
    peer = types.InputPeerUser(user_id=42, access_hash=1)
    peer.access_hash = None
    with pytest.raises(TypeError, match="access_hash"):
        peer.write()

    request = functions.users.GetUsers(id=[types.InputUserSelf()])
    request.id = None
    with pytest.raises(TypeError, match="id"):
        request.write()


def test_bare_vectors_round_trip():
    rule = types.AccessPointRule(
        phone_prefix_rules=b"+1",
        dc_id=2,
        ips=[types.IpPort(ipv4=1, port=443)],
    )
    data = rule.write()
    # a bare vector: the item count follows the string, no vector id
    assert 0x1CB5C415 not in struct.unpack(f"<{len(data) // 4}I", data)
    parsed = read_object(rule.ID, data[4:])
    assert parsed.ips[0].port == 443


def test_the_self_flag_is_named_is_self():
    """`user.self` would clash with the receiver: it is `is_self`, as in
    Pyrogram, both ways over the wire."""
    me = types.User(id=5, is_self=True, first_name="Me")
    data = me.write()
    parsed = read_object(int.from_bytes(data[:4], "little"), data[4:])
    assert parsed.is_self is True
    assert parsed.first_name == "Me"
    with pytest.raises(TypeError):
        types.User(id=5, self=True)


def test_save_file_returns_the_raw_input_file(tmp_path):

    from conftest import NativeRecorder
    from oxigram import Client

    uploaded = types.InputFile(id=7, parts=1, name="a.txt", md5_checksum="")
    app = Client("t_save", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"save_file": uploaded.write()})
    object.__setattr__(app, "_client", native)
    path = tmp_path / "a.txt"
    path.write_text("x")

    saved = app.save_file(str(path))
    assert isinstance(saved, types.InputFile)
    assert (saved.id, saved.name) == (7, "a.txt")
    assert native.last("save_file").args == {
        "media": str(path),
        "file_name": None,
        "progress": None,
    }
    assert app.save_file(None) is None
