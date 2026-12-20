"""A user account's privacy settings past Pyrogram 2.0.106: the rules of
one setting (`PrivacyRule` and its kinds) and the account-wide
`GlobalPrivacySettings`."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from .chat_info import AcceptedGiftTypes
from .object import Object

if TYPE_CHECKING:
    from ..client import Client


class PrivacyRule(Object):
    """One rule of a privacy setting (:meth:`Client.get_privacy`,
    :meth:`Client.set_privacy`). Rules are checked in order and the first
    one that matches a user decides; it is one of the ``PrivacyRule*``
    classes.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): What the rule does: ``"allow_all"``,
            ``"allow_contacts"``, ``"allow_close_friends"``,
            ``"allow_premium"``, ``"allow_bots"``, ``"allow_users"``,
            ``"allow_chats"``, ``"disallow_all"``, ``"disallow_contacts"``,
            ``"disallow_bots"``, ``"disallow_users"`` or ``"disallow_chats"``.
    """

    def __init__(self, *, type: str) -> None:
        self.type = type

    async def _to_dict(self, client: Client) -> dict[str, Any]:
        return {"type": self.type}

    @staticmethod
    def _parse(data: dict[str, Any]) -> PrivacyRule:
        kind = data.get("type") or ""
        if kind in ("allow_users", "disallow_users"):
            cls_users = PrivacyRuleAllowUsers if kind == "allow_users" else PrivacyRuleDisallowUsers
            return cls_users(user_ids=list(data.get("user_ids") or []))
        if kind in ("allow_chats", "disallow_chats"):
            cls_chats = PrivacyRuleAllowChats if kind == "allow_chats" else PrivacyRuleDisallowChats
            return cls_chats(chat_ids=list(data.get("chat_ids") or []))
        plain = _PLAIN.get(kind)
        return plain() if plain is not None else PrivacyRule(type=kind)


class PrivacyRuleAllowAll(PrivacyRule):
    """Allow everyone.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"allow_all"``.
    """

    def __init__(self) -> None:
        super().__init__(type="allow_all")


class PrivacyRuleAllowContacts(PrivacyRule):
    """Allow your contacts.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"allow_contacts"``.
    """

    def __init__(self) -> None:
        super().__init__(type="allow_contacts")


class PrivacyRuleAllowCloseFriends(PrivacyRule):
    """Allow your close friends.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"allow_close_friends"``.
    """

    def __init__(self) -> None:
        super().__init__(type="allow_close_friends")


class PrivacyRuleAllowPremium(PrivacyRule):
    """Allow Telegram Premium users (for :attr:`~oxigram.enums.PrivacyKey.CHAT_INVITE`
    and :attr:`~oxigram.enums.PrivacyKey.NO_PAID_MESSAGES`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"allow_premium"``.
    """

    def __init__(self) -> None:
        super().__init__(type="allow_premium")


class PrivacyRuleAllowBots(PrivacyRule):
    """Allow bots and Mini Apps.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"allow_bots"``.
    """

    def __init__(self) -> None:
        super().__init__(type="allow_bots")


class PrivacyRuleDisallowAll(PrivacyRule):
    """Disallow everyone.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"disallow_all"``.
    """

    def __init__(self) -> None:
        super().__init__(type="disallow_all")


class PrivacyRuleDisallowContacts(PrivacyRule):
    """Disallow your contacts.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"disallow_contacts"``.
    """

    def __init__(self) -> None:
        super().__init__(type="disallow_contacts")


class PrivacyRuleDisallowBots(PrivacyRule):
    """Disallow bots and Mini Apps.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"disallow_bots"``.
    """

    def __init__(self) -> None:
        super().__init__(type="disallow_bots")


class PrivacyRuleAllowUsers(PrivacyRule):
    """Allow some users.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"allow_users"``.
        user_ids (list[int | str]): The users: numeric user ids or usernames
            (with or without ``@``). Rules Telegram returns hold ids.
    """

    def __init__(self, *, user_ids: list[int | str]) -> None:
        super().__init__(type="allow_users")
        self.user_ids = user_ids

    async def _to_dict(self, client: Client) -> dict[str, Any]:
        return {
            "type": self.type,
            "user_ids": [await client._resolve_chat_id(user) for user in self.user_ids],
        }


class PrivacyRuleDisallowUsers(PrivacyRuleAllowUsers):
    """Disallow some users.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"disallow_users"``.
        user_ids (list[int | str]): The users: numeric user ids or usernames
            (with or without ``@``). Rules Telegram returns hold ids.
    """

    def __init__(self, *, user_ids: list[int | str]) -> None:
        super().__init__(user_ids=user_ids)
        self.type = "disallow_users"


class PrivacyRuleAllowChats(PrivacyRule):
    """Allow the members of some groups.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"allow_chats"``.
        chat_ids (list[int | str]): The groups: numeric chat ids or usernames
            (with or without ``@``). Rules Telegram returns hold ids.
    """

    def __init__(self, *, chat_ids: list[int | str]) -> None:
        super().__init__(type="allow_chats")
        self.chat_ids = chat_ids

    async def _to_dict(self, client: Client) -> dict[str, Any]:
        return {
            "type": self.type,
            "chat_ids": [await client._resolve_chat_id(chat) for chat in self.chat_ids],
        }


class PrivacyRuleDisallowChats(PrivacyRuleAllowChats):
    """Disallow the members of some groups.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        type (str): ``"disallow_chats"``.
        chat_ids (list[int | str]): The groups: numeric chat ids or usernames
            (with or without ``@``). Rules Telegram returns hold ids.
    """

    def __init__(self, *, chat_ids: list[int | str]) -> None:
        super().__init__(chat_ids=chat_ids)
        self.type = "disallow_chats"


_PLAIN: dict[str, Callable[[], PrivacyRule]] = {
    "allow_all": PrivacyRuleAllowAll,
    "allow_contacts": PrivacyRuleAllowContacts,
    "allow_close_friends": PrivacyRuleAllowCloseFriends,
    "allow_premium": PrivacyRuleAllowPremium,
    "allow_bots": PrivacyRuleAllowBots,
    "disallow_all": PrivacyRuleDisallowAll,
    "disallow_contacts": PrivacyRuleDisallowContacts,
    "disallow_bots": PrivacyRuleDisallowBots,
}


class GlobalPrivacySettings(Object):
    """A user account's account-wide privacy settings
    (:meth:`Client.get_global_privacy_settings`).

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        archive_and_mute_new_chats_from_unknown_users (bool): New chats from
            users who aren't contacts are archived and muted.
        keep_unmuted_chats_archived (bool): Unmuted archived chats stay
            archived when a new message arrives.
        keep_chats_from_folders_archived (bool): Archived chats that are in
            a folder stay archived when a new message arrives.
        hide_read_marks (bool): Others don't see when you read their
            messages, and you don't see when they read yours.
        new_chats_require_premium (bool): Only contacts and Telegram Premium
            users may start a chat with you.
        incoming_paid_message_star_count (int): How many Telegram Stars
            users who aren't contacts pay for each message they send you
            (see :attr:`~oxigram.enums.PrivacyKey.NO_PAID_MESSAGES` for
            exceptions). ``0`` when messages are free.
        show_gift_button (bool): A gift button always shows in the message
            field of chats with you.
        accepted_gift_types (AcceptedGiftTypes): The kinds of gifts you
            accept.
    """

    def __init__(
        self,
        *,
        archive_and_mute_new_chats_from_unknown_users: bool = False,
        keep_unmuted_chats_archived: bool = False,
        keep_chats_from_folders_archived: bool = False,
        hide_read_marks: bool = False,
        new_chats_require_premium: bool = False,
        incoming_paid_message_star_count: int = 0,
        show_gift_button: bool = False,
        accepted_gift_types: AcceptedGiftTypes | None = None,
    ) -> None:
        self.archive_and_mute_new_chats_from_unknown_users = (
            archive_and_mute_new_chats_from_unknown_users
        )
        self.keep_unmuted_chats_archived = keep_unmuted_chats_archived
        self.keep_chats_from_folders_archived = keep_chats_from_folders_archived
        self.hide_read_marks = hide_read_marks
        self.new_chats_require_premium = new_chats_require_premium
        self.incoming_paid_message_star_count = incoming_paid_message_star_count
        self.show_gift_button = show_gift_button
        self.accepted_gift_types = accepted_gift_types

    @classmethod
    def _from_dict(cls, data: dict[str, Any]) -> GlobalPrivacySettings:
        return cls(
            archive_and_mute_new_chats_from_unknown_users=bool(
                data.get("archive_and_mute_new_chats_from_unknown_users")
            ),
            keep_unmuted_chats_archived=bool(data.get("keep_unmuted_chats_archived")),
            keep_chats_from_folders_archived=bool(data.get("keep_chats_from_folders_archived")),
            hide_read_marks=bool(data.get("hide_read_marks")),
            new_chats_require_premium=bool(data.get("new_chats_require_premium")),
            incoming_paid_message_star_count=data.get("incoming_paid_message_star_count") or 0,
            show_gift_button=bool(data.get("show_gift_button")),
            accepted_gift_types=AcceptedGiftTypes._from_dict(data.get("accepted_gift_types")),
        )
