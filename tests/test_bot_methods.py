"""Bot commands, menu buttons, default rights, web app answers, games, and
the user-side inline and callback calls, against a mock native client."""

from __future__ import annotations

import asyncio
import inspect
import json

import pytest
from conftest import NativeRecorder
from oxigram import Client, types


def _client(**replies) -> tuple[Client, NativeRecorder]:
    app = Client("t_bots", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(replies)
    object.__setattr__(app, "_client", native)
    return app, native


def run(value):
    """Await a coroutine; a method called outside a loop already ran
    synchronously (see `oxigram.sync`) and is its own result."""
    return asyncio.run(value) if inspect.iscoroutine(value) else value


@pytest.mark.parametrize(
    ("scope", "expected"),
    [
        (None, {"type": "default"}),
        (types.BotCommandScopeAllPrivateChats(), {"type": "all_private_chats"}),
        (types.BotCommandScopeAllGroupChats(), {"type": "all_group_chats"}),
        (types.BotCommandScopeAllChatAdministrators(), {"type": "all_chat_administrators"}),
        (types.BotCommandScopeChat(-1001), {"type": "chat", "chat_id": -1001}),
        (
            types.BotCommandScopeChatAdministrators(-1001),
            {"type": "chat_administrators", "chat_id": -1001},
        ),
        (
            types.BotCommandScopeChatMember(-1001, 5),
            {"type": "chat_member", "chat_id": -1001, "user_id": 5},
        ),
    ],
)
def test_bot_commands_by_scope(scope, expected):
    app, native = _client(
        set_bot_commands=True,
        get_bot_commands=json.dumps([{"command": "start", "description": "Start"}]),
        delete_bot_commands=True,
    )
    commands = [types.BotCommand("start", "Start")]
    assert run(app.set_bot_commands(commands, scope, "en")) is True
    call = native.last("set_bot_commands")
    assert json.loads(call["commands_json"]) == [{"command": "start", "description": "Start"}]
    assert json.loads(call["scope_json"]) == expected
    assert call["language_code"] == "en"

    assert run(app.get_bot_commands(scope)) == commands
    assert json.loads(native.last("get_bot_commands")["scope_json"]) == expected
    assert run(app.delete_bot_commands(scope)) is True
    assert json.loads(native.last("delete_bot_commands")["scope_json"]) == expected


def test_menu_buttons():
    app, native = _client(
        get_chat_menu_button=json.dumps({"type": "web_app", "text": "Open", "url": "https://x"})
    )
    button = types.MenuButtonWebApp("Open", types.WebAppInfo("https://x"))
    assert run(app.set_chat_menu_button(5, button)) is True
    call = native.last("set_chat_menu_button")
    assert call["chat_id"] == 5
    assert json.loads(call["button_json"]) == {
        "type": "web_app",
        "text": "Open",
        "url": "https://x",
    }
    run(app.set_chat_menu_button())
    call = native.last("set_chat_menu_button")
    assert call["chat_id"] is None
    assert json.loads(call["button_json"]) == {"type": "default"}

    got = run(app.get_chat_menu_button(5))
    assert isinstance(got, types.MenuButtonWebApp)
    assert got.web_app.url == "https://x"
    native.replies["get_chat_menu_button"] = json.dumps({"type": "commands"})
    assert isinstance(run(app.get_chat_menu_button()), types.MenuButtonCommands)
    assert native.last("get_chat_menu_button")["chat_id"] is None


def test_default_privileges():
    app, native = _client(
        set_bot_default_privileges=True,
        get_bot_default_privileges=json.dumps({"can_delete_messages": True}),
    )
    privileges = types.ChatPrivileges(can_delete_messages=True)
    assert run(app.set_bot_default_privileges(privileges, for_channels=True)) is True
    call = native.last("set_bot_default_privileges")
    assert json.loads(call["privileges_json"])["can_delete_messages"] is True
    assert call["for_channels"] is True

    got = run(app.get_bot_default_privileges())
    assert got.can_delete_messages is True
    native.replies["get_bot_default_privileges"] = None
    assert run(app.get_bot_default_privileges()) is None


def test_answer_web_app_query_sends_the_result_descriptor():
    app, native = _client(answer_web_app_query="AgAA")
    result = types.InlineQueryResultArticle("T", types.InputTextMessageContent("hi"), id="r")
    sent = run(app.answer_web_app_query("q1", result))
    assert sent.inline_message_id == "AgAA"
    call = native.last("answer_web_app_query")
    assert call["web_app_query_id"] == "q1"
    assert json.loads(call["result_json"])["send_message"]["message"] == "hi"


def test_game_scores():
    message = {"v": 1, "id": 9, "chat": {"v": 1, "id": 5, "type": "private"}}
    app, native = _client(
        set_game_score=json.dumps(message),
        get_game_high_scores=json.dumps(
            [{"user": {"id": 5, "first_name": "Ann"}, "score": 42, "position": 1}]
        ),
    )
    edited = run(app.set_game_score(5, 42, chat_id=5, message_id=9))
    assert isinstance(edited, types.Message)
    assert native.last("set_game_score").args == {
        "user_id": 5,
        "score": 42,
        "chat_id": 5,
        "message_id": 9,
        "force": False,
        "edit_message": True,
    }
    native.replies["set_game_score"] = None
    assert run(app.set_game_score(5, 1, True, True, 5, 9)) is True
    assert native.last("set_game_score")["edit_message"] is False
    with pytest.raises(ValueError):
        run(app.set_game_score(5, 1))

    (row,) = run(app.get_game_high_scores(5, 5, 9))
    assert isinstance(row, types.GameHighScore)
    assert (row.user.first_name, row.score, row.position) == ("Ann", 42, 1)


class _Invoker:
    """Records `Client.invoke` requests (and resolves peers) for the
    raw-backed methods."""

    def __init__(self, app, answer=None):
        self.requests = []
        from oxigram import raw

        async def invoke(query, retries=None, timeout=None, sleep_threshold=None):
            self.requests.append(query)
            if isinstance(answer, BaseException):
                raise answer
            return answer

        async def resolve_peer(peer_id):
            return raw.types.InputPeerUser(user_id=int(peer_id), access_hash=1)

        object.__setattr__(app, "invoke", invoke)
        object.__setattr__(app, "resolve_peer", resolve_peer)


def test_inline_bot_results_and_sending_one():
    from oxigram import raw

    app, _ = _client()
    invoker = _Invoker(app, answer="results")
    assert run(app.get_inline_bot_results(77, "cats", latitude=1.0, longitude=2.0)) == "results"
    (request,) = invoker.requests
    assert isinstance(request, raw.functions.messages.GetInlineBotResults)
    assert request.query == "cats"
    assert request.geo_point.lat == 1.0

    run(app.send_inline_bot_result(5, 123, "r1", reply_to_message_id=9))
    request = invoker.requests[-1]
    assert isinstance(request, raw.functions.messages.SendInlineBotResult)
    assert (request.query_id, request.id) == (123, "r1")
    assert request.reply_to.reply_to_msg_id == 9


def test_inline_bot_timeouts_raise_timeout_error():
    from oxigram import errors

    app, _ = _client()
    _Invoker(
        app, answer=errors.from_native(json.dumps({"kind": "rpc", "code": -503, "name": "TIMEOUT"}))
    )
    with pytest.raises(TimeoutError):
        run(app.get_inline_bot_results(77, "cats"))


def test_message_click_presses_inline_and_reply_buttons():
    app, native = _client(
        send_message=json.dumps({"v": 1, "id": 3, "chat": {"v": 1, "id": 5, "type": "private"}})
    )
    invoker = _Invoker(app, answer="answer")
    message = types.Message._from_dict(app, {"id": 9, "chat": {"id": 5, "type": "private"}})
    message.reply_markup = types.InlineKeyboardMarkup(
        [
            [types.InlineKeyboardButton("a", callback_data="A")],
            [
                types.InlineKeyboardButton("b", url="https://b"),
                types.InlineKeyboardButton("c", switch_inline_query="q"),
            ],
        ]
    )
    assert run(message.click()) == "answer"
    assert invoker.requests[-1].data == b"A"
    assert invoker.requests[-1].msg_id == 9
    assert run(message.click(1)) == "https://b"
    assert run(message.click(1, 1)) == "q"
    assert run(message.click("b")) == "https://b"
    for bad in ((5,), (3, 3), ("nope",)):
        with pytest.raises(ValueError):
            run(message.click(*bad))

    message.reply_markup = types.ReplyKeyboardMarkup([["yes", "no"]])
    run(message.click("no"))
    assert native.last("send_message")["text"] == "no"

    message.reply_markup = None
    with pytest.raises(ValueError, match="keyboard"):
        run(message.click())
