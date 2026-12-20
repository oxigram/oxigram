"""Chat folders, past Pyrogram 2.0.106: `Folder`, and the shareable links
that add one to another account (`FolderInviteLink`, `FolderInvite`)."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .._compat import legacy_entities
from .chat import Chat
from .message_entity import MessageEntity
from .object import Object

if TYPE_CHECKING:
    from ..client import Client
    from ..enums import ParseMode


def _chats(client: Client | None, data: list[dict[str, Any]] | None) -> list[Chat]:
    chats = []
    for item in data or []:
        chat = Chat._from_dict(item)
        if chat is not None:
            if client is not None:
                chat._bind(client)
            chats.append(chat)
    return chats


def _entities(
    client: Client | None, data: list[dict[str, Any]] | None
) -> list[MessageEntity] | None:
    return legacy_entities(client, [MessageEntity(**entity) for entity in data or []]) or None


class Folder(Object):
    """A chat folder of the account, as :meth:`Client.get_folders` returns it.

    A folder shows the chats it includes, by kind (``include_*``) or one by
    one (``included_chats``), less the ones it excludes. A shareable folder
    (``is_shareable``), one with links or added from one, only lists chats.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        id (int): The folder's id, 2-255.
        title (str): The folder's name.
        entities (list[MessageEntity]): The custom emoji and formatting in the
            name. ``None`` when it has none.
        emoji (str): The emoji of the folder's icon. ``None`` for the default
            icon.
        color (int): The color of the folder's tag, 0-6. ``None`` when it has
            no tag.
        animate_custom_emoji (bool): Whether custom emoji in the name play.
        is_shareable (bool): Whether the folder has links, or was added from
            one: it can only list chats then.
        has_my_invite_links (bool): Whether the account made links to the
            folder.
        pinned_chats (list[Chat]): The chats pinned at the top of the folder.
        included_chats (list[Chat]): The chats always in the folder.
        excluded_chats (list[Chat]): The chats never in the folder.
        include_contacts (bool): Whether chats with contacts are in it.
        include_non_contacts (bool): Whether chats with other users are in it.
        include_groups (bool): Whether groups are in it.
        include_channels (bool): Whether channels are in it.
        include_bots (bool): Whether chats with bots are in it.
        exclude_muted (bool): Whether muted chats are left out.
        exclude_read (bool): Whether chats with no unread messages are left
            out.
        exclude_archived (bool): Whether archived chats are left out.
    """

    def __init__(
        self,
        *,
        id: int,
        title: str = "",
        entities: list[MessageEntity] | None = None,
        emoji: str | None = None,
        color: int | None = None,
        animate_custom_emoji: bool = True,
        is_shareable: bool = False,
        has_my_invite_links: bool = False,
        pinned_chats: list[Chat] | None = None,
        included_chats: list[Chat] | None = None,
        excluded_chats: list[Chat] | None = None,
        include_contacts: bool = False,
        include_non_contacts: bool = False,
        include_groups: bool = False,
        include_channels: bool = False,
        include_bots: bool = False,
        exclude_muted: bool = False,
        exclude_read: bool = False,
        exclude_archived: bool = False,
    ) -> None:
        self.id = id
        self.title = title
        self.entities = entities
        self.emoji = emoji
        self.color = color
        self.animate_custom_emoji = animate_custom_emoji
        self.is_shareable = is_shareable
        self.has_my_invite_links = has_my_invite_links
        self.pinned_chats = pinned_chats or []
        self.included_chats = included_chats or []
        self.excluded_chats = excluded_chats or []
        self.include_contacts = include_contacts
        self.include_non_contacts = include_non_contacts
        self.include_groups = include_groups
        self.include_channels = include_channels
        self.include_bots = include_bots
        self.exclude_muted = exclude_muted
        self.exclude_read = exclude_read
        self.exclude_archived = exclude_archived

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> Folder:
        folder = cls(
            id=data["id"],
            title=data.get("title") or "",
            entities=_entities(client, data.get("entities")),
            emoji=data.get("emoji") or None,
            color=data.get("color"),
            animate_custom_emoji=data.get("animate_custom_emoji") is not False,
            is_shareable=bool(data.get("is_shareable")),
            has_my_invite_links=bool(data.get("has_my_invite_links")),
            pinned_chats=_chats(client, data.get("pinned_chats")),
            included_chats=_chats(client, data.get("included_chats")),
            excluded_chats=_chats(client, data.get("excluded_chats")),
            include_contacts=bool(data.get("include_contacts")),
            include_non_contacts=bool(data.get("include_non_contacts")),
            include_groups=bool(data.get("include_groups")),
            include_channels=bool(data.get("include_channels")),
            include_bots=bool(data.get("include_bots")),
            exclude_muted=bool(data.get("exclude_muted")),
            exclude_read=bool(data.get("exclude_read")),
            exclude_archived=bool(data.get("exclude_archived")),
        )
        folder._client = client
        return folder

    # -- bound methods ---------------------------------------------------------

    def _bound(self) -> Client:
        if self._client is None:
            raise ConnectionError("this Folder is not bound to a client")
        return self._client

    def _ids(self, chats: list[Chat]) -> list[int | str]:
        return [chat.id for chat in chats if chat.id is not None]

    async def delete(self) -> bool:
        """Delete this folder. Its chats stay in the chat list.

        A shortcut for :meth:`Client.delete_folder` with ``folder_id``
        filled in.

        Returns:
            ``True`` on success.

        Raises:
            ConnectionError: When the folder isn't bound to a client.

        Example:
            ```python
            await folder.delete()
            ```
        """
        return await self._bound().delete_folder(self.id)

    async def edit(
        self,
        title: str | None = None,
        *,
        parse_mode: ParseMode | None = None,
        entities: list[MessageEntity] | None = None,
        emoji: str | None = None,
        color: int | None = None,
    ) -> Folder:
        """Rename this folder, or change its icon or tag color.

        A shortcut for :meth:`Client.edit_folder` with ``folder_id`` filled
        in; it takes the folder's other settings too.

        Args:
            title: The new name, 1-12 characters. Left out, it stays.
            parse_mode: How to parse ``title``; :attr:`~oxigram.enums.ParseMode.DEFAULT`
                (Markdown and HTML) unless :meth:`Client.set_parse_mode` changed it.
            entities: Formatting entities (custom emoji) in ``title``, instead
                of parsing it with ``parse_mode``.
            emoji: The emoji of the folder's icon. An empty string restores the
                default icon; left out, it stays.
            color: The color of the folder's tag, 0-6, ``-1`` to remove the tag.
                Left out, it stays.

        Returns:
            The folder as changed.

        Raises:
            ConnectionError: When the folder isn't bound to a client.

        Example:
            ```python
            await folder.edit("Work 💼", color=2)
            ```
        """
        return await self._bound().edit_folder(
            self.id, title, parse_mode=parse_mode, entities=entities, emoji=emoji, color=color
        )

    async def include_chat(self, chat_id: int | str) -> Folder:
        """Always show a chat in this folder.

        A shortcut for :meth:`Client.edit_folder` that adds the chat to
        ``included_chats`` (and takes it out of ``excluded_chats``).

        Args:
            chat_id: The chat: a numeric chat id or a username (with or without
                ``@``).

        Returns:
            The folder as changed.

        Raises:
            ConnectionError: When the folder isn't bound to a client.

        Example:
            ```python
            await folder.include_chat("oxigram")
            ```
        """
        client = self._bound()
        resolved = await client._resolve_chat_id(chat_id)
        return await client.edit_folder(
            self.id,
            included_chats=[*self._ids(self.included_chats), resolved],
            excluded_chats=[i for i in self._ids(self.excluded_chats) if i != resolved],
        )

    async def exclude_chat(self, chat_id: int | str) -> Folder:
        """Never show a chat in this folder.

        A shortcut for :meth:`Client.edit_folder` that adds the chat to
        ``excluded_chats`` (and takes it out of the pinned and included
        chats).

        Args:
            chat_id: The chat: a numeric chat id or a username (with or without
                ``@``).

        Returns:
            The folder as changed.

        Raises:
            ConnectionError: When the folder isn't bound to a client.

        Example:
            ```python
            await folder.exclude_chat("oxigram")
            ```
        """
        client = self._bound()
        resolved = await client._resolve_chat_id(chat_id)
        return await client.edit_folder(
            self.id,
            pinned_chats=[i for i in self._ids(self.pinned_chats) if i != resolved],
            included_chats=[i for i in self._ids(self.included_chats) if i != resolved],
            excluded_chats=[*self._ids(self.excluded_chats), resolved],
        )

    async def pin_chat(self, chat_id: int | str) -> Folder:
        """Pin a chat at the top of this folder.

        A shortcut for :meth:`Client.edit_folder` that adds the chat to
        ``pinned_chats`` (and takes it out of ``excluded_chats``).

        Args:
            chat_id: The chat: a numeric chat id or a username (with or without
                ``@``).

        Returns:
            The folder as changed.

        Raises:
            ConnectionError: When the folder isn't bound to a client.

        Example:
            ```python
            await folder.pin_chat("me")
            ```
        """
        client = self._bound()
        resolved = await client._resolve_chat_id(chat_id)
        return await client.edit_folder(
            self.id,
            pinned_chats=[*self._ids(self.pinned_chats), resolved],
            excluded_chats=[i for i in self._ids(self.excluded_chats) if i != resolved],
        )

    async def remove_chat(self, chat_id: int | str) -> Folder:
        """Take a chat out of this folder's pinned, included and excluded chats.

        A shortcut for :meth:`Client.edit_folder`. The chat may still show in
        the folder through the kinds of chats it includes.

        Args:
            chat_id: The chat: a numeric chat id or a username (with or without
                ``@``).

        Returns:
            The folder as changed.

        Raises:
            ConnectionError: When the folder isn't bound to a client.

        Example:
            ```python
            await folder.remove_chat("oxigram")
            ```
        """
        client = self._bound()
        resolved = await client._resolve_chat_id(chat_id)
        return await client.edit_folder(
            self.id,
            pinned_chats=[i for i in self._ids(self.pinned_chats) if i != resolved],
            included_chats=[i for i in self._ids(self.included_chats) if i != resolved],
            excluded_chats=[i for i in self._ids(self.excluded_chats) if i != resolved],
        )

    async def create_invite_link(
        self, chat_ids: list[int | str] | None = None, name: str | None = None
    ) -> FolderInviteLink:
        """Make a link that adds this folder to another account.

        A shortcut for :meth:`Client.create_folder_invite_link` with
        ``folder_id`` filled in.

        Args:
            chat_ids: The chats the link adds: groups and channels of the
                folder. Left out, every group and channel the folder includes.
            name: The link's name, only shown to you.

        Returns:
            The new link.

        Raises:
            ConnectionError: When the folder isn't bound to a client.

        Example:
            ```python
            link = await folder.create_invite_link(name="Friends")
            print(link.invite_link)
            ```
        """
        if chat_ids is None:
            chat_ids = [
                chat.id
                for chat in [*self.pinned_chats, *self.included_chats]
                if chat.id is not None and chat.id < 0
            ]
        return await self._bound().create_folder_invite_link(self.id, chat_ids, name)


class FolderInviteLink(Object):
    """A link that adds a shareable folder and its chats to another account.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        invite_link (str): The link (``https://t.me/addlist/...``).
        name (str): The link's name, only shown to its creator. ``None`` when
            it has none.
        chats (list[Chat]): The chats the link adds.
    """

    def __init__(
        self, *, invite_link: str, name: str | None = None, chats: list[Chat] | None = None
    ) -> None:
        self.invite_link = invite_link
        self.name = name
        self.chats = chats or []

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> FolderInviteLink:
        return cls(
            invite_link=data.get("invite_link") or "",
            name=data.get("name") or None,
            chats=_chats(client, data.get("chats")),
        )


class FolderInvite(Object):
    """What a folder link adds, as :meth:`Client.check_folder_invite_link`
    returns it.

    For a folder the account didn't add yet it has the folder's name and
    chats; for one it did, the folder's id and the chats it still lacks.

    New in oxigram, past Pyrogram 2.0.106.

    Attributes:
        folder_id (int): The id of the account's folder the link added.
            ``None`` when the account hasn't added it.
        title (str): The folder's name. ``None`` when the account added it.
        entities (list[MessageEntity]): The custom emoji and formatting in the
            name. ``None`` when it has none.
        emoji (str): The emoji of the folder's icon. ``None`` for the default
            icon.
        animate_custom_emoji (bool): Whether custom emoji in the name play.
        chats (list[Chat]): The chats :meth:`Client.join_folder` would join:
            every chat of a new folder, the ones added since for a folder the
            account has.
        joined_chats (list[Chat]): The folder's chats the account already
            has, for a folder it added.
    """

    def __init__(
        self,
        *,
        folder_id: int | None = None,
        title: str | None = None,
        entities: list[MessageEntity] | None = None,
        emoji: str | None = None,
        animate_custom_emoji: bool = True,
        chats: list[Chat] | None = None,
        joined_chats: list[Chat] | None = None,
    ) -> None:
        self.folder_id = folder_id
        self.title = title
        self.entities = entities
        self.emoji = emoji
        self.animate_custom_emoji = animate_custom_emoji
        self.chats = chats or []
        self.joined_chats = joined_chats or []

    @classmethod
    def _parse(cls, client: Client | None, data: dict[str, Any]) -> FolderInvite:
        return cls(
            folder_id=data.get("folder_id"),
            title=data.get("title"),
            entities=_entities(client, data.get("entities")),
            emoji=data.get("emoji") or None,
            animate_custom_emoji=data.get("animate_custom_emoji") is not False,
            chats=_chats(client, data.get("chats")),
            joined_chats=_chats(client, data.get("joined_chats")),
        )
