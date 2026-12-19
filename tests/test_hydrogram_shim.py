"""The hydrogram shim must expose oxigram objects under Hydrogram's paths."""

from __future__ import annotations

import pytest


def test_shim_reexports_same_objects():
    import hydrogram
    import oxigram

    assert hydrogram.Client is oxigram.Client
    assert hydrogram.idle is oxigram.idle
    assert hydrogram.StopPropagation is oxigram.StopPropagation
    assert hydrogram.__version__ == oxigram.__version__


def test_shim_submodules():
    import hydrogram
    import oxigram

    assert hydrogram.types.Message is oxigram.types.Message
    assert hydrogram.types.CallbackQuery is oxigram.types.CallbackQuery
    assert hydrogram.types.InlineKeyboardMarkup is oxigram.types.InlineKeyboardMarkup
    assert hydrogram.types.ChatPrivileges is oxigram.types.ChatPrivileges

    from hydrogram.enums import ChatMemberStatus, ChatType

    assert ChatType is oxigram.enums.ChatType
    assert ChatMemberStatus is oxigram.enums.ChatMemberStatus

    from hydrogram.errors import BadRequest, PeerIdInvalid

    assert BadRequest is oxigram.errors.BadRequest
    assert PeerIdInvalid is oxigram.errors.PeerIdInvalid

    from hydrogram.errors.exceptions import BadRequest as ViaExceptions

    assert ViaExceptions is BadRequest

    from hydrogram.handlers import CallbackQueryHandler, MessageHandler

    assert MessageHandler is oxigram.handlers.MessageHandler
    assert CallbackQueryHandler is oxigram.handlers.CallbackQueryHandler

    from hydrogram.filters import command
    from oxigram.filters import command as ox_command

    assert command is ox_command


def test_hydrogram_style_import_lines():
    """The exact import lines EduuRobot and other Hydrogram bots use."""
    exec(
        "from hydrogram import Client, filters\n"
        "from hydrogram.types import Message\n"
        "from hydrogram.enums import ChatType, ParseMode, ChatMemberStatus\n"
        "from hydrogram.errors import BadRequest\n"
        "from hydrogram.errors.exceptions import BadRequest as BR\n"
    )


def test_helpers_ikb():
    from hydrogram.helpers import ikb

    markup = ikb(
        [
            [("One", "data1"), "Two"],
            [("Docs", "https://example.com", "url"), ("Share", "q", "switch_inline_query")],
        ]
    )
    rows = markup._to_native()["rows"]
    assert rows == [
        [{"text": "One", "callback_data": "data1"}, {"text": "Two", "callback_data": "Two"}],
        [
            {"text": "Docs", "url": "https://example.com"},
            {"text": "Share", "switch_inline_query": "q"},
        ],
    ]


def test_helpers_round_trip_and_reply_keyboards():
    from hydrogram.helpers import bki, force_reply, ikb, kb, kbtn

    rows = [[["One", "data1"], ["Docs", "https://example.com", "url"]]]
    assert bki(ikb(rows)) == rows

    keyboard = kb([["Yes", {"text": "Where?", "request_location": True}]], resize_keyboard=True)
    assert keyboard.keyboard[0][1].request_location is True
    assert keyboard.resize_keyboard is True
    assert kbtn("x").text == "x"
    assert force_reply().selective is True


def test_helpers_array_chunk():
    from hydrogram.helpers import array_chunk

    assert array_chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]
    with pytest.raises(ValueError):
        array_chunk([1], 0)


def test_raw_layer_is_exposed():
    from hydrogram.raw.all import layer

    assert isinstance(layer, int)


def test_raw_is_an_attribute_after_a_bare_import():
    import subprocess
    import sys

    # a fresh interpreter, so no earlier test has imported hydrogram.raw already
    code = "import hydrogram; print(hydrogram.raw.functions.Ping.QUALNAME)"
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "functions.Ping"
