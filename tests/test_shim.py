"""The pyrogram shim must expose oxigram objects under pyrogram's import paths."""

from __future__ import annotations

from datetime import UTC
from pathlib import Path

import pytest


def test_shim_reexports_same_objects():
    import oxigram
    import pyrogram

    # a subclass pinned to Pyrogram 2.0.106 behavior (oxigram.client.legacy)
    assert issubclass(pyrogram.Client, oxigram.Client)
    assert pyrogram.Client._legacy and not oxigram.Client._legacy
    assert pyrogram.idle is oxigram.idle
    assert pyrogram.StopPropagation is oxigram.StopPropagation
    assert pyrogram.ContinuePropagation is oxigram.ContinuePropagation
    assert pyrogram.__version__ == oxigram.__version__


def test_shim_submodules():
    import oxigram

    # types: see test_shims_export_every_public_type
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


def test_shims_export_every_public_error():
    """The shims star-re-export ``oxigram.errors``, so a class missing from
    its ``__all__`` would silently vanish from ``pyrogram.errors`` /
    ``hydrogram.errors`` (EduuRobot hit exactly that with
    ``UserNotParticipant``). Every error class reachable from the module,
    its own, the code families and the generated ones, must be listed and
    importable through both shims."""
    import inspect

    import hydrogram.errors
    import oxigram.errors
    import pyrogram.errors

    classes = {
        name
        for name, value in vars(oxigram.errors).items()
        if inspect.isclass(value)
        and issubclass(value, BaseException)
        and value.__module__.startswith(("oxigram.errors", "oxigram.rpc_error", "oxigram._rpc"))
    }
    assert len(classes) > 500
    assert classes <= set(oxigram.errors.__all__)

    for name in classes:
        assert getattr(pyrogram.errors, name, None) is getattr(oxigram.errors, name)
        assert getattr(hydrogram.errors, name, None) is getattr(oxigram.errors, name)

    # the exact import that broke EduuRobot
    exec("from hydrogram.errors import BadRequest, UserNotParticipant")
    exec("from pyrogram.errors import BadRequest, UserNotParticipant")


def test_shims_export_every_public_type():
    """Same pin for the types package: every class ``oxigram.types``
    defines must survive both shims' star re-exports."""
    import inspect

    import hydrogram.types
    import oxigram.types
    import pyrogram.types

    classes = {
        name
        for name, value in vars(oxigram.types).items()
        if inspect.isclass(value) and value.__module__.startswith("oxigram.types")
    }
    assert classes, "the types package defines no classes?"

    for name in classes:
        assert getattr(pyrogram.types, name, None) is getattr(oxigram.types, name)
        assert getattr(hydrogram.types, name, None) is getattr(oxigram.types, name)


def test_raw_is_an_attribute_after_a_bare_import():
    import subprocess
    import sys

    # a fresh interpreter, so no earlier test has imported pyrogram.raw already
    code = "import pyrogram; print(pyrogram.raw.functions.Ping.QUALNAME)"
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "functions.Ping"


# Names oxigram added past Pyrogram 2.0.106: the frozen shims leave them out.
NEW_IN_OXIGRAM = {
    "filters": {
        "forum_topic_closed",
        "forum_topic_created",
        "forum_topic_edited",
        "forum_topic_reopened",
        "general_forum_topic_hidden",
        "general_forum_topic_unhidden",
        "story",
        "topic_message",
        "users_shared",
        "chat_shared",
        "giveaway",
        "giveaway_winners",
        "giveaway_created",
        "giveaway_completed",
        "boost_added",
        "invoice",
        "paid_media",
        "successful_payment",
        "refunded_payment",
        "gift",
        "unique_gift",
        "gift_upgrade_sent",
        "checklist",
        "checklist_tasks_done",
        "checklist_tasks_added",
        "poll_option_added",
        "poll_option_deleted",
        "chat_background_set",
        "write_access_allowed",
        "proximity_alert_triggered",
        "message_auto_delete_timer_changed",
        "chat_owner_left",
        "chat_owner_changed",
        "paid_message_price_changed",
        "direct_message_price_changed",
        "paid_messages_waived",
        "suggested_post_info",
        "suggested_post_approved",
        "suggested_post_approval_failed",
        "suggested_post_declined",
        "suggested_post_paid",
        "suggested_post_refunded",
        "direct_messages_topic",
        "managed_bot_created",
        "community_chat_added",
        "community_chat_removed",
        "community_chat_joined",
        "ton_wallet_transfer",
        "passport_data",
        "live_photo",
        "widget",
    },
    "handlers": {
        "ProfileWidgetQueryHandler",
        "SharedWidgetQueryHandler",
        "WidgetQueryHandler",
        "GuestMessageHandler",
        "StoppedMessageGenerationHandler",
        "SubscriptionHandler",
        "ManagedBotHandler",
        "PollAnswerHandler",
        "PurchasedPaidMediaHandler",
        "ShippingQueryHandler",
        "PreCheckoutQueryHandler",
        "RemovedChatBoostHandler",
        "ChatBoostHandler",
        "DeletedBusinessMessagesHandler",
        "EditedBusinessMessageHandler",
        "BusinessMessageHandler",
        "BusinessConnectionHandler",
        "MessageReactionCountUpdatedHandler",
        "MessageReactionUpdatedHandler",
        "StealthModeHandler",
        "StoriesReadHandler",
        "StoryHandler",
        "StoryReactionHandler",
    },
}


@pytest.mark.parametrize("package", ["filters", "handlers"])
def test_shims_export_every_public_name(package):
    """The filters and handlers shims list their names one by one, so a
    name Pyrogram has must be added to both shims as well; names past
    Pyrogram 2.0.106 stay out of them."""
    import importlib

    ours = importlib.import_module(f"oxigram.{package}")
    pyrogram_names = set(ours.__all__) - NEW_IN_OXIGRAM[package]
    for shim in ("pyrogram", "hydrogram"):
        module = importlib.import_module(f"{shim}.{package}")
        missing = [
            name
            for name in sorted(pyrogram_names)
            if getattr(module, name, None) is not getattr(ours, name)
        ]
        assert not missing, f"{shim}.{package} lacks {missing}"
        assert pyrogram_names <= set(module.__all__)
        assert not NEW_IN_OXIGRAM[package] & set(module.__all__)


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_utils_and_sync_modules(shim):
    import importlib

    utils = importlib.import_module(f"{shim}.utils")
    sync = importlib.import_module(f"{shim}.sync")
    from oxigram import raw

    assert utils.get_channel_id(-1001234567890) == 1234567890
    assert utils.get_peer_id(raw.types.PeerChannel(channel_id=5)) == -1000000000005
    assert utils.get_peer_id(raw.types.PeerChat(chat_id=5)) == -5
    assert utils.get_raw_peer_id(raw.types.PeerUser(user_id=7)) == 7
    assert utils.zero_datetime().tzinfo is UTC
    assert utils.zero_datetime().timestamp() == 0
    for msg_id in (
        raw.types.InputBotInlineMessageID(dc_id=2, id=123456789, access_hash=-42),
        raw.types.InputBotInlineMessageID64(dc_id=4, owner_id=777, id=55, access_hash=-9),
    ):
        packed = utils.pack_inline_message_id(msg_id)
        unpacked = utils.unpack_inline_message_id(packed)
        assert (type(unpacked), unpacked.id) == (type(msg_id), msg_id.id)
    # the same packing the native core gives updates
    assert (
        utils.pack_inline_message_id(
            raw.types.InputBotInlineMessageID(dc_id=2, id=123456789, access_hash=-42)
        )
        == "AgAAABXNWwcAAAAA1v________8"
    )
    assert utils.itob(1)[-1] == 1 and len(utils.itob(1)) == 256
    assert utils.btoi(b"\x01\x00") == 256
    assert getattr(sync.idle, "__oxigram_sync__", False)
    assert importlib.import_module(shim).utils is utils


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_emoji_constants(shim):
    import importlib

    emoji = importlib.import_module(f"{shim}.emoji")
    assert emoji.THUMBS_UP == "\U0001f44d"
    assert emoji.THUMBS_UP_MEDIUM_SKIN_TONE == "\U0001f44d\U0001f3fd"
    assert emoji.RED_HEART == "\u2764\ufe0f"
    assert emoji.KEYCAP_DIGIT_ONE == "1\ufe0f\u20e3"
    assert emoji.FIRST_PLACE_MEDAL == "\U0001f947"
    assert emoji.MAN_S_SHOE == "\U0001f45e"
    assert emoji.FLAG_ANTIGUA_ANDAMP_BARBUDA == emoji.FLAG_ANTIGUA_AND_BARBUDA
    assert emoji.FLAG_TURKEY == emoji.FLAG_TURKIYE
    assert emoji.HASH_SIGN == "#\ufe0f"
    assert emoji.LIGHT_SKIN_TONE == "\U0001f3fb"
    assert emoji.ZERO_WIDTH_JOINER == "\u200d"
    assert importlib.import_module(shim).emoji is emoji


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_filter_composition_classes_are_exported(shim):
    import importlib

    filters = importlib.import_module(f"{shim}.filters")
    assert isinstance(filters.text & filters.private, filters.AndFilter)
    assert isinstance(filters.text | filters.private, filters.OrFilter)
    assert isinstance(~filters.text, filters.InvertFilter)
    assert filters.CUSTOM_FILTER_NAME == "CustomFilter"


def test_legacy_client_keeps_the_class_level_and_sync_surface(tmp_path):
    """The shim's Client subclass still takes plugin-style decorators and
    works without ``await``, like oxigram's."""
    import pyrogram
    from oxigram.client.base import Cache

    async def handler(client, message):
        pass

    pyrogram.Client.on_message()(handler)
    assert handler.handlers[0][0] is pyrogram.handlers.MessageHandler

    app = pyrogram.Client("legacy", api_id=1, api_hash="x", workdir=str(tmp_path))
    assert app._legacy
    assert isinstance(app.message_cache, Cache)
    assert getattr(pyrogram.Client.send_message, "__oxigram_sync__", False)


_PYROGRAM_MODULES = [
    line
    for line in (Path(__file__).parent / "pyrogram_modules.txt").read_text().splitlines()
    if line and not line.startswith("#")
]


@pytest.mark.parametrize("prefix", ["pyrogram", "hydrogram"])
def test_shims_import_every_pyrogram_module_path(prefix):
    """Bots import from Pyrogram's deep paths too
    (``pyrogram.errors.exceptions.bad_request_400``,
    ``pyrogram.types.messages_and_media.message``, ...): every one of them
    imports, and what it exports is the oxigram object of that name."""
    import importlib
    import inspect

    import oxigram
    import oxigram.errors
    import oxigram.types.formatted

    oxigram_objects = {
        **{n: getattr(oxigram.errors, n) for n in oxigram.errors.__all__},
        **vars(oxigram.types),
        **vars(oxigram.enums),
        **vars(oxigram.handlers),
        "Client": oxigram.client.legacy.Client,
        "Str": oxigram.types.formatted.Str,
    }
    del oxigram_objects["Link"]  # checked below
    for path in _PYROGRAM_MODULES:
        module = importlib.import_module(f"{prefix}.{path}")
        parent, _, leaf = f"{prefix}.{path}".rpartition(".")
        assert getattr(importlib.import_module(parent), leaf) is module
        for name, value in vars(module).items():
            if inspect.isclass(value) and name[:1].isupper() and name in oxigram_objects:
                assert value is oxigram_objects[name], (path, name)
        leaf_class = "".join(word.title() for word in leaf.split("_"))
        if path.count(".") == 2 and not path.startswith("errors"):
            # a leaf module holds the class it is named after
            assert getattr(module, leaf_class) is oxigram_objects[leaf_class], path
    # the mention link, not oxigram.types.Link (a poll media type)
    user_module = importlib.import_module(f"{prefix}.types.user_and_chats.user")
    assert user_module.Link is oxigram.types.formatted.Link


def test_shim_error_modules_group_errors_by_code():
    import oxigram.errors
    from pyrogram.errors import FloodWait, PeerIdInvalid
    from pyrogram.errors.exceptions import bad_request_400, flood_420, forbidden_403
    from pyrogram.errors.exceptions.bad_request_400 import BadRequest
    from pyrogram.errors.rpc_error import RPCError, UnknownError

    assert bad_request_400.PeerIdInvalid is PeerIdInvalid
    assert flood_420.FloodWait is FloodWait
    assert BadRequest is oxigram.errors.BadRequest
    assert RPCError is oxigram.errors.RPCError and UnknownError is oxigram.errors.UnknownError
    assert not hasattr(bad_request_400, "FloodWait")
    for module, code in ((bad_request_400, 400), (flood_420, 420), (forbidden_403, 403)):
        classes = [v for v in vars(module).values() if isinstance(v, type) and v is not RPCError]
        assert len(classes) > 5
        assert all(code == cls.CODE for cls in classes)


def test_shim_transport_errors_and_constants():
    import pyrogram
    from pyrogram.errors import (
        BadMsgNotification,
        CDNFileHashMismatch,
        SecurityCheckMismatch,
        SecurityError,
    )
    from pyrogram.utils import (
        MAX_CHANNEL_ID,
        MAX_USER_ID,
        MAX_USER_ID_OLD,
        MIN_CHANNEL_ID,
        MIN_CHAT_ID,
    )

    assert str(BadMsgNotification(48)).startswith("[48] ")
    assert issubclass(SecurityCheckMismatch, SecurityError)
    assert issubclass(CDNFileHashMismatch, SecurityError)
    with pytest.raises(SecurityCheckMismatch, match="Check failed: salt"):
        SecurityCheckMismatch.check(False, "salt")
    SecurityError.check(True, "fine")
    assert (MIN_CHANNEL_ID, MAX_CHANNEL_ID, MIN_CHAT_ID) == (
        -1002147483647,
        -1000000000000,
        -2147483647,
    )
    assert (MAX_USER_ID_OLD, MAX_USER_ID) == (2147483647, 999999999999)
    assert pyrogram.crypto_executor is not None


def test_shim_workdir_defaults_to_the_script_directory(tmp_path, monkeypatch):
    """Pyrogram keeps the session next to the script, so a bot started from
    another directory (systemd, cron) finds it; oxigram's own Client keeps
    the current directory. A session only in the current directory (written
    there by earlier oxigram versions) is still used."""
    import oxigram
    import pyrogram

    bot_dir, cwd = tmp_path / "bot", tmp_path / "elsewhere"
    bot_dir.mkdir()
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    monkeypatch.setattr("sys.argv", [str(bot_dir / "bot.py")])

    assert pyrogram.Client("my", api_id=1, api_hash="x").workdir == bot_dir
    assert oxigram.Client("my", api_id=1, api_hash="x").workdir == Path(".")
    assert pyrogram.Client("my", api_id=1, api_hash="x", workdir="w").workdir == Path("w")

    (cwd / "my.session").touch()
    assert pyrogram.Client("my", api_id=1, api_hash="x").workdir == Path(".")
    (bot_dir / "my.session").touch()
    assert pyrogram.Client("my", api_id=1, api_hash="x").workdir == bot_dir


def _legacy_client(replies=None):
    """A shim Client with the recording fake standing in for the core."""
    import pyrogram
    from conftest import NativeRecorder

    app = pyrogram.Client("legacy_fake", api_id=1, api_hash="x", workers=1, in_memory=True)
    native = NativeRecorder(replies or {})
    object.__setattr__(app, "_client", native)
    return app, native


def test_shim_download_media_resolves_relative_paths_against_the_script(tmp_path, monkeypatch):
    import os

    import oxigram
    from conftest import NativeRecorder

    bot_dir, cwd = tmp_path / "bot", tmp_path / "elsewhere"
    bot_dir.mkdir()
    cwd.mkdir()
    monkeypatch.chdir(cwd)
    monkeypatch.setattr("sys.argv", [str(bot_dir / "bot.py")])

    app, native = _legacy_client({"download_media": lambda params: params["file_path"]})
    assert app.download_media("ID", file_name="x.bin") == str(bot_dir / "downloads" / "x.bin")
    assert app.download_media("ID", file_name="out/x.bin") == str(bot_dir / "out" / "x.bin")
    absolute = str(tmp_path / "abs" / "x.bin")
    assert app.download_media("ID", file_name=absolute) == absolute

    # oxigram's own client keeps the current directory
    ox = oxigram.Client("ox_fake", api_id=1, api_hash="x", workers=1, in_memory=True)
    object.__setattr__(ox, "_client", NativeRecorder(native.replies))
    assert ox.download_media("ID", file_name="x.bin") == os.path.join(cwd, "downloads", "x.bin")


@pytest.mark.parametrize("shim", ["pyrogram", "hydrogram"])
def test_shim_import_makes_an_event_loop_current(shim):
    """Pyrogram scripts call asyncio.get_event_loop() at module level (or
    start an AsyncIOScheduler there) before app.run(); importing Pyrogram
    made a loop current for that, which Python 3.14 no longer does itself."""
    import subprocess
    import sys

    script = (
        f"import asyncio, {shim}\n"
        "loop = asyncio.get_event_loop()\n"
        "fired = []\n"
        "loop.call_soon(fired.append, 1)\n"
        f"app = {shim}.Client('x', api_id=1, api_hash='h', in_memory=True)\n"
        "async def main():\n"
        "    await asyncio.sleep(0)\n"
        "app.run(main())\n"
        "assert fired == [1], fired\n"
    )
    subprocess.run([sys.executable, "-W", "error::DeprecationWarning", "-c", script], check=True)


def _message_dict(message_id, **fields):
    chat = {"v": 1, "id": -1001, "type": "supergroup", "title": "G"}
    return {"v": 1, "id": message_id, "date": 1, "chat": chat, **fields}


def test_shim_copy_message_drops_the_keyboard_unless_given():
    """Pyrogram's copy_message sends the copy without the original's
    keyboard (Message.copy keeps it); oxigram's keeps it in both."""
    import oxigram
    from conftest import NativeRecorder

    replies = {
        "get_messages": [_message_dict(5, text="hi", reply_markup={"type": "remove"})],
        "send_message": _message_dict(30, text="hi"),
    }
    legacy, native = _legacy_client(replies)
    legacy.copy_message(77, -1001, 5)
    assert native.last("send_message")["reply_markup"] is None

    app = oxigram.Client("ox_copy", api_id=1, api_hash="h", workers=1, in_memory=True)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    app.copy_message(77, -1001, 5)
    assert native.last("send_message")["reply_markup"] is not None


def test_shim_copy_media_group_blanks_the_other_captions_for_a_string():
    """With ``captions="X"``, Pyrogram captions the first item and removes
    the others' captions; oxigram keeps the others' own."""
    import oxigram
    from conftest import NativeRecorder

    album = [
        _message_dict(
            i, media_group_id="13579", media="photo", photo={"file_id": f"P{i}"}, caption="own"
        )
        for i in (5, 6)
    ]
    replies = {
        "get_messages": lambda params: [m for m in album if m["id"] in params["message_ids"]],
        "send_media_group": [_message_dict(20), _message_dict(21)],
    }
    legacy, native = _legacy_client(replies)
    legacy.copy_media_group(99, -1001, 5, captions="X")
    assert [item[2]["caption"] for item in native.last("send_media_group")["items"]] == ["X", ""]

    app = oxigram.Client("ox_album", api_id=1, api_hash="h", workers=1, in_memory=True)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    app.copy_media_group(99, -1001, 5, captions="X")
    assert [item[2]["caption"] for item in native.last("send_media_group")["items"]] == ["X", "own"]
