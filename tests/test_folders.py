"""Chat folders and their shareable links, past Pyrogram 2.0.106."""

from __future__ import annotations

import oxigram
import pytest
from conftest import NativeRecorder
from oxigram.types import Chat, Folder, FolderInvite, FolderInviteLink, MessageEntity
from test_message_effects import run

CHANNEL = {"v": 1, "id": -1001234567890, "type": "channel", "title": "News"}
GROUP = {"v": 1, "id": -42, "type": "group", "title": "Team"}
ME = {"v": 1, "id": 7, "type": "private", "first_name": "Me"}

WORK = {
    "v": 1,
    "id": 2,
    "title": "Work",
    "entities": [{"type": "bold", "offset": 0, "length": 1}],
    "emoji": "💼",
    "color": 3,
    "animate_custom_emoji": False,
    "is_shareable": False,
    "has_my_invite_links": False,
    "pinned_chats": [ME],
    "included_chats": [GROUP],
    "excluded_chats": [CHANNEL],
    "include_contacts": True,
    "include_groups": True,
    "exclude_muted": True,
}
SHARED = {
    "v": 1,
    "id": 3,
    "title": "Shared",
    "entities": None,
    "emoji": None,
    "color": None,
    "animate_custom_emoji": True,
    "is_shareable": True,
    "has_my_invite_links": True,
    "pinned_chats": [],
    "included_chats": [CHANNEL],
    "excluded_chats": [],
}
FOLDERS = {"tags_enabled": True, "folders": [WORK, SHARED]}
LINK = {"v": 1, "invite_link": "https://t.me/addlist/abc", "name": "Friends", "chats": [CHANNEL]}


def _client(replies=None):
    app = oxigram.Client("t_folders", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder({"get_folders": FOLDERS, "update_folder": True, **(replies or {})})
    object.__setattr__(app, "_client", native)
    return app, native


def test_get_folders():
    app, native = _client()
    work, shared = run(app.get_folders())
    assert isinstance(work, Folder) and (work.id, work.title, work.emoji) == (2, "Work", "💼")
    assert isinstance(work.entities[0], MessageEntity)
    assert (work.color, work.animate_custom_emoji, work.is_shareable) == (3, False, False)
    assert [chat.id for chat in work.pinned_chats] == [7]
    assert isinstance(work.included_chats[0], Chat) and work.included_chats[0].title == "Team"
    assert [chat.id for chat in work.excluded_chats] == [-1001234567890]
    assert (work.include_contacts, work.include_groups, work.include_bots) == (True, True, False)
    assert work.exclude_muted and not work.exclude_read
    assert shared.is_shareable and shared.has_my_invite_links and shared.entities is None
    assert native.last("get_folders").args == {}


def _saved_as_4(native):
    """``get_folders`` replies: folder 4 exists once ``update_folder`` ran."""

    def reply(_args):
        if any(call.name == "update_folder" for call in native.calls):
            return {"folders": [WORK, SHARED, {**SHARED, "id": 4, "title": "New"}]}
        return FOLDERS

    return reply


def test_create_folder_takes_the_first_free_id():
    app, native = _client()
    native.replies["get_folders"] = _saved_as_4(native)
    folder = run(
        app.create_folder(
            "New", emoji="📁", included_chats=[-42], include_bots=True, exclude_read=True
        )
    )
    assert isinstance(folder, Folder) and folder.id == 4
    call = native.last("update_folder")
    assert call["folder_id"] == 4
    assert call["entities"] is None
    sent = call["folder"]
    assert (sent["title"], sent["emoji"], sent["color"]) == ("New", "📁", None)
    assert sent["included_chats"] == [-42] and sent["pinned_chats"] == []
    assert sent["include_bots"] and sent["exclude_read"] and not sent["include_groups"]
    assert sent["is_shareable"] is False and sent["animate_custom_emoji"] is True


def test_create_folder_parses_the_title():
    app, native = _client()
    native.replies["get_folders"] = _saved_as_4(native)
    run(app.create_folder("**Bold**"))
    call = native.last("update_folder")
    assert call["folder"]["title"] == "Bold"
    assert call["entities"][0]["type"] == "bold"


def test_edit_folder_changes_only_what_is_given():
    app, native = _client()
    run(app.edit_folder(2, color=-1, emoji="", excluded_chats=[]))
    call = native.last("update_folder")
    sent = call["folder"]
    assert call["folder_id"] == 2
    assert (sent["title"], sent["emoji"], sent["color"]) == ("Work", None, None)
    assert call["entities"] == [{"type": "bold", "offset": 0, "length": 1}]
    assert sent["animate_custom_emoji"] is False
    assert sent["pinned_chats"] == [7] and sent["included_chats"] == [-42]
    assert sent["excluded_chats"] == []
    assert sent["include_contacts"] and sent["exclude_muted"] and not sent["include_bots"]

    run(app.edit_folder(3, "Renamed"))
    sent = native.last("update_folder")["folder"]
    assert sent["is_shareable"] is True and sent["title"] == "Renamed"
    assert sent["included_chats"] == [-1001234567890]

    with pytest.raises(ValueError):
        run(app.edit_folder(9, "Missing"))


def test_folder_bound_methods():
    app, native = _client({"create_folder_invite_link": LINK})
    (work, shared) = run(app.get_folders())
    run(work.include_chat(-1001234567890))
    sent = native.last("update_folder")["folder"]
    assert sent["included_chats"] == [-42, -1001234567890] and sent["excluded_chats"] == []
    run(work.exclude_chat(-42))
    sent = native.last("update_folder")["folder"]
    assert sent["included_chats"] == [] and sent["excluded_chats"] == [-1001234567890, -42]
    run(work.pin_chat(-1001234567890))
    sent = native.last("update_folder")["folder"]
    assert sent["pinned_chats"] == [7, -1001234567890] and sent["excluded_chats"] == []
    run(work.remove_chat(7))
    assert native.last("update_folder")["folder"]["pinned_chats"] == []
    run(work.edit("Job", color=1))
    sent = native.last("update_folder")["folder"]
    assert (sent["title"], sent["color"]) == ("Job", 1)

    assert run(work.delete()) is True
    assert native.last("update_folder").args == {"folder_id": 2, "folder": None, "entities": None}

    link = run(shared.create_invite_link(name="Friends"))
    assert isinstance(link, FolderInviteLink)
    assert native.last("create_folder_invite_link").args == {
        "folder_id": 3,
        "chat_ids": [-1001234567890],
        "name": "Friends",
    }


def test_reorder_folders():
    app, native = _client({"reorder_folders": True})
    assert run(app.reorder_folders([3, 2])) is True
    assert native.last("reorder_folders").args == {"order": [0, 3, 2]}
    run(app.reorder_folders([3, 2], main_chat_list_position=1))
    assert native.last("reorder_folders").args == {"order": [3, 0, 2]}


def test_folder_invite_links():
    app, native = _client(
        {
            "create_folder_invite_link": LINK,
            "get_folder_invite_links": [LINK],
            "edit_folder_invite_link": LINK,
            "delete_folder_invite_link": True,
        }
    )
    link = run(app.create_folder_invite_link(3, [-1001234567890]))
    assert (link.invite_link, link.name) == ("https://t.me/addlist/abc", "Friends")
    assert isinstance(link.chats[0], Chat)
    assert native.last("create_folder_invite_link")["name"] == ""

    (link,) = run(app.get_folder_invite_links(3))
    assert native.last("get_folder_invite_links").args == {"folder_id": 3}

    run(app.edit_folder_invite_link(3, "https://t.me/addlist/abc", name="Family"))
    assert native.last("edit_folder_invite_link").args == {
        "folder_id": 3,
        "slug": "abc",
        "chat_ids": None,
        "name": "Family",
    }
    run(app.edit_folder_invite_link(3, "abc", chat_ids=[-42]))
    assert native.last("edit_folder_invite_link")["chat_ids"] == [-42]

    assert run(app.delete_folder_invite_link(3, "t.me/addlist/abc")) is True
    assert native.last("delete_folder_invite_link").args == {"folder_id": 3, "slug": "abc"}

    with pytest.raises(ValueError):
        run(app.delete_folder_invite_link(3, "https://t.me/joinchat/abc"))


def test_check_and_join_folder():
    new = {
        "v": 1,
        "folder_id": None,
        "title": "News",
        "entities": None,
        "emoji": "📰",
        "chats": [CHANNEL, GROUP],
        "joined_chats": [],
    }
    app, native = _client({"check_folder_invite_link": new, "join_folder": None})
    invite = run(app.check_folder_invite_link("https://t.me/addlist/abc"))
    assert isinstance(invite, FolderInvite)
    assert (invite.folder_id, invite.title, invite.emoji) == (None, "News", "📰")
    assert [chat.id for chat in invite.chats] == [-1001234567890, -42]
    assert native.last("check_folder_invite_link").args == {"slug": "abc"}

    assert run(app.join_folder("https://t.me/addlist/abc")) is True
    assert native.last("join_folder").args == {"slug": "abc", "chat_ids": [-1001234567890, -42]}
    run(app.join_folder("abc", chat_ids=[-42]))
    assert native.last("join_folder")["chat_ids"] == [-42]

    native.replies["check_folder_invite_link"] = {
        "v": 1,
        "folder_id": 3,
        "chats": [],
        "joined_chats": [CHANNEL],
    }
    invite = run(app.check_folder_invite_link("abc"))
    assert invite.folder_id == 3 and invite.title is None
    assert [chat.id for chat in invite.joined_chats] == [-1001234567890]
    native.calls.clear()
    assert run(app.join_folder("abc")) is False
    assert [call.name for call in native.calls] == ["check_folder_invite_link"]


def test_leave_folder():
    app, native = _client({"leave_folder": None})
    assert run(app.leave_folder(3)) is True
    assert native.last("leave_folder").args == {"folder_id": 3, "chat_ids": []}
    run(app.leave_folder(3, keep_chats=False))
    assert native.last("leave_folder").args == {"folder_id": 3, "chat_ids": [-1001234567890]}
