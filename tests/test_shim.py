"""The pyrogram shim must expose oxigram objects under pyrogram's import paths."""

from __future__ import annotations


def test_shim_reexports_same_objects():
    import oxigram
    import pyrogram

    assert pyrogram.Client is oxigram.Client
    assert pyrogram.idle is oxigram.idle
    assert pyrogram.StopPropagation is oxigram.StopPropagation
    assert pyrogram.ContinuePropagation is oxigram.ContinuePropagation
    assert pyrogram.__version__ == oxigram.__version__


def test_shim_submodules():
    import oxigram
    import pyrogram

    assert pyrogram.types.Message is oxigram.types.Message
    assert pyrogram.types.User is oxigram.types.User
    assert pyrogram.types.Chat is oxigram.types.Chat

    from pyrogram.enums import ChatType, ParseMode

    assert ChatType is oxigram.enums.ChatType
    assert ParseMode is oxigram.enums.ParseMode

    from oxigram.handlers import MessageHandler as OxMessageHandler
    from pyrogram.handlers import MessageHandler

    assert MessageHandler is OxMessageHandler

    from pyrogram.errors import FloodWait, RPCError

    assert RPCError is oxigram.errors.RPCError
    assert FloodWait is oxigram.errors.FloodWait

    from oxigram.filters import command as ox_command
    from pyrogram.filters import command

    assert command is ox_command


def test_pyrogram_style_import_line():
    """The exact import line a Pyrogram bot starts with."""
    exec("from pyrogram import Client, filters\nfrom pyrogram.types import Message\n")
