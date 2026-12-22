"""``Object``, the base of the types: printing, pickling, equality."""

from __future__ import annotations

import json
import re

from oxigram.types import Message


def _message(**extra):
    data = {"id": 1, "text": "hi", "date": 0, "chat": {"id": 5, "type": "private"}}
    return Message._from_dict(None, {**data, **extra})


def test_str_writes_values_that_are_not_objects_as_their_repr():
    message = _message()
    match = re.match(r"h(i)", "hi")
    message.matches = [match]
    message.slotted = object.__new__(type("Slotted", (), {"__slots__": ()}))
    message.plain = type("Plain", (), {})()
    dumped = json.loads(str(message))
    assert dumped["matches"] == [repr(match)]
    assert dumped["slotted"] == repr(message.slotted)
    assert dumped["plain"] == repr(message.plain)


def test_str_masks_phone_numbers():
    from oxigram.types import Contact, User

    user = User(id=5, first_name="Ann", phone_number="+15550100")
    assert json.loads(str(user))["phone_number"] == "*********"
    assert user.phone_number == "+15550100"
    contact = Contact(phone_number="+15550100", first_name="Ann")
    assert json.loads(str(contact))["phone_number"] == "*********"


class _UnpicklableClient:
    """Holds a queue, as the real client does: it can't be pickled or copied."""

    def __init__(self):
        import queue

        self.queue = queue.SimpleQueue()
        self.sent: list[tuple] = []

    async def send_message(self, chat_id, text, **kwargs):
        self.sent.append((chat_id, text))


def test_pickle_leaves_the_client_behind_and_bind_restores_it():
    import pickle

    from oxigram.types import ChatMember

    client = _UnpicklableClient()
    message = _message(from_user={"id": 7, "first_name": "Ann"})
    message.bind(client)  # type: ignore[arg-type]

    restored = pickle.loads(pickle.dumps(message))
    assert restored == message
    assert restored._client is None
    assert restored.chat._client is None
    restored.bind(client)  # type: ignore[arg-type]
    assert restored.from_user._client is client
    restored.reply_text("back")  # run to completion by the sync wrapper
    assert client.sent == [(5, "back")]

    member = ChatMember._from_dict({"status": "member", "user": {"id": 7}})
    restored_member = pickle.loads(pickle.dumps(member))
    assert restored_member.user.id == 7


def test_copies_stay_bound_to_the_same_client():
    import copy

    client = _UnpicklableClient()
    message = _message()
    message.bind(client)  # type: ignore[arg-type]
    for copied in (copy.copy(message), copy.deepcopy(message)):
        assert copied is not message
        assert copied._client is client
        assert copied.chat._client is client
    deep = copy.deepcopy(message)
    assert deep.chat is not message.chat
    deep.chat.title = "changed"
    assert message.chat.title is None


def test_chat_member_users_and_chat_are_bound_and_printed():
    from oxigram.types import ChatMember

    client = _UnpicklableClient()
    member = ChatMember._from_dict(
        {
            "status": "restricted",
            "user": {"id": 7, "first_name": "Ann"},
            "chat": {"id": -100, "type": "channel"},
            "invited_by": {"id": 8},
            "promoted_by": {"id": 9},
            "restricted_by": {"id": 10},
        },
        client,  # type: ignore[arg-type]
    )
    assert member._client is client
    for user in (member.user, member.invited_by, member.promoted_by, member.restricted_by):
        assert user is not None
        assert user._client is client
    assert member.chat is not None
    assert member.chat._client is client
    dumped = json.loads(str(member))
    assert dumped["user"]["id"] == 7
    assert dumped["restricted_by"]["id"] == 10
    assert dumped["chat"]["id"] == -100
    assert "_client" not in dumped


def test_objects_compare_by_their_public_attributes():
    import pytest
    from oxigram.enums import MessageEntityType
    from oxigram.types import ChatPermissions, InlineKeyboardButton, MessageEntity

    assert ChatPermissions(can_send_messages=True) == ChatPermissions(can_send_messages=True)
    assert ChatPermissions(can_send_messages=True) != ChatPermissions(can_send_messages=False)
    bold = MessageEntity(type=MessageEntityType.BOLD, offset=0, length=2)
    assert bold == MessageEntity(type=MessageEntityType.BOLD, offset=0, length=2)
    assert bold != MessageEntity(type=MessageEntityType.BOLD, offset=1, length=2)
    assert InlineKeyboardButton("a", callback_data="x") == InlineKeyboardButton(
        "a", callback_data="x"
    )
    assert bold != "bold"
    # as in Pyrogram, value-compared objects are unhashable...
    with pytest.raises(TypeError):
        hash(bold)
    # ...except those that keep their own identity-based hash
    assert hash(_message()) == hash(_message())


def test_constructors_bind_the_client_they_are_given():
    from oxigram.types import CallbackQuery, Chat, Dialog, InlineQuery, User

    client = _UnpicklableClient()
    chat = Chat(id=5, type="private", client=client)  # type: ignore[arg-type]
    assert chat._client is client
    assert User(id=7, client=client)._client is client  # type: ignore[arg-type]
    assert CallbackQuery(id="1", client=client).client is client  # type: ignore[arg-type]
    assert InlineQuery(id="1", client=client)._client is client  # type: ignore[arg-type]
    assert Dialog(chat=Chat(id=5), client=client)._client is client  # type: ignore[arg-type]

    message = Message(id=1, chat=Chat(id=5, type="private"), client=client)  # type: ignore[arg-type]
    assert message.client is client
    assert message.chat is not None and message.chat._client is client
    assert "client" not in vars(message)
    message.reply_text("hi", quote=False)
    assert client.sent == [(5, "hi")]


def test_unset_attributes_are_not_stored():
    from oxigram.types import Chat, User
    from oxigram.types.object import _stored

    message = _message(from_user={"id": 7, "first_name": "Ann"})
    for obj in (message, message.chat, message.from_user, Chat(id=1), User(id=1), Message(id=1)):
        str(obj), repr(obj), obj == obj  # none of these fill it in
        unset = [name for name, value in _stored(obj).items() if value is None]
        assert unset in ([], ["_client"])
    assert message.photo is None and message.chat.title is None
    assert message.outgoing is False and message.empty is False
    assert not hasattr(message, "no_such_attribute")


def test_vars_has_every_attribute_in_declaration_order():
    message = _message()
    message.reply_to_message = Message(id=3)
    message.custom = None  # an attribute of the bot's own
    names = list(vars(message))
    assert names[:4] == ["_client", "id", "text", "caption"]
    assert names.index("reply_to_message") == names.index("reply_to_message_id") + 1
    assert names[-1] == "custom"
    assert vars(message)["photo"] is None
    # and it is the object's own dict, as ever
    message.__dict__["photo"] = "new"
    assert message.photo == "new"
    message.photo = None
    assert vars(message)["photo"] is None
    assert vars(message) is vars(message)


def test_filled_in_and_sparse_objects_are_equal_and_print_the_same():
    from oxigram.types import Object

    class Holder(Object):
        def __init__(self, message):
            self.message = message

    sparse, filled = _message(), _message()
    vars(filled), vars(filled.chat)
    assert str(sparse) == str(filled)
    assert Holder(sparse) == Holder(filled)
    assert Object.__eq__(sparse, filled)
