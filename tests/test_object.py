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
