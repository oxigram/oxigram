from _typeshed import SupportsGetItem
from typing import Any, Final, SupportsFloat, SupportsIndex, final

__all__ = ["CORE_VERSION", "LAYER", "SCHEMA_VERSION", "OxigramError", "PyClient", "build_session", "parse_command", "tl_schema"]

CORE_VERSION: Final[str]

LAYER: Final[int]
"""
The MTProto layer of the bundled grammers schema — what
`pyrogram.raw.all.layer` / `hydrogram.raw.all.layer` report.
"""

SCHEMA_VERSION: Final[int]

@final
class OxigramError(Exception):
    def __new__(cls, /, payload: str) -> OxigramError: ...
    def __str__(self, /) -> str: ...
    @property
    def payload(self, /) -> str:
        """
        JSON payload; `str(e)` (what the Python layer parses) returns it.
        """

@final
class PyClient:
    def __new__(cls, /, api_id: SupportsIndex, api_hash: str, session_path: str, device_model: str | None = None, system_version: str | None = None, app_version: str | None = None, lang_code: str | None = None, ipv6: bool = False, sleep_threshold: SupportsIndex = 10, proxy_url: str | None = None, test_mode: bool = False) -> PyClient:
        """
        Open the session file, start the connection pool and connect to
        Telegram. The device and app fields are what `initConnection`
        reports (grammers' defaults when left out); requests sleep through
        flood waits of up to `sleep_threshold` seconds, then raise.
        `proxy_url` (`socks5://[user:password@]host:port`) routes every
        connection through a SOCKS5 proxy, and `test_mode` connects to
        Telegram's test datacenters.
        """
    async def accept_terms_of_service(self, /, terms_of_service_id: str) -> bool:
        """
        Accept the terms of service a sign-up presented, by their id.
        """
    async def activate_stealth_mode(self, /, past: bool = True, future: bool = True) -> str | None:
        """
        Turn on stealth mode (Premium): erase the account's views of the
        last 5 minutes (`past`) and hide those of the next 25 (`future`).
        Returns the mode as schema `stealth_mode` JSON.
        """
    async def add_chat_members(self, /, chat_id: SupportsIndex, user_ids: SupportsGetItem[int, SupportsIndex], forward_limit: SupportsIndex = 100) -> None:
        """
        Add users to a group or channel. Basic groups take one user per
        request and show new members up to `forward_limit` old messages.
        """
    async def add_contact(self, /, user_id: SupportsIndex, first_name: str, last_name: str = ..., phone_number: str = ..., share_phone_number: bool = False) -> str:
        """
        Add a user to the account's contacts under a name. Returns the user
        as `user` JSON.
        """
    async def answer_callback_query(self, /, query_id: SupportsIndex, text: str | None = None, show_alert: bool = False, url: str | None = None, cache_time: SupportsIndex = 0) -> None:
        """
        Answer an inline callback button press.
        """
    async def answer_inline_query(self, /, query_id: SupportsIndex, results_json: str, cache_time: SupportsIndex = 300, is_gallery: bool = False, is_personal: bool = False, next_offset: str | None = None, switch_pm_text: str | None = None, switch_pm_param: str | None = None) -> None:
        """
        Answer an inline query with result descriptors (a JSON array; see
        `inline_results`), their texts and entities already parsed by the
        Python layer.
        """
    async def answer_web_app_query(self, /, web_app_query_id: str, result_json: str) -> str | None:
        """
        Answer a web app query with an inline result descriptor (see
        `inline_results`); returns the sent message's inline message id, if
        any.
        """
    async def ban_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, until_date: SupportsIndex | None = None) -> str | None:
        """
        Ban (and kick) a member. `until_date` is a unix timestamp, if any.
        Returns the service message the kick produced as `message` JSON, if
        Telegram sent one.
        """
    async def block_user(self, /, user_id: SupportsIndex, blocked: bool = True) -> bool:
        """
        Block a user (or, with `blocked` false, unblock them).
        """
    async def can_send_story(self, /, chat_id: SupportsIndex) -> int:
        """
        How many more stories the account may post in a chat now; a chat
        it cannot post in raises the reason.
        """
    async def check_chat_invite(self, /, invite_hash: str) -> str:
        """
        What an invite link's hash leads to: the chat's marked id when the
        account can see the chat (`{"chat_id"}`), else a preview
        (`{"preview": {"title", "type", "members_count", "photo",
        "members"}}`).
        """
    async def check_password(self, /, password: str) -> str:
        """
        Answer the 2FA password challenge; returns the signed-in user (JSON).
        A wrong password raises `PASSWORD_HASH_INVALID`.
        """
    async def create_channel(self, /, title: str, description: str, megagroup: bool) -> str:
        """
        Create a broadcast channel, or with `megagroup` a supergroup.
        Returns it as `chat` JSON.
        """
    async def create_chat_invite_link(self, /, chat_id: SupportsIndex, name: str | None = None, expire_date: SupportsIndex | None = None, member_limit: SupportsIndex | None = None, creates_join_request: bool = False) -> str:
        """
        Create an additional invite link for a chat. Returns it as
        `chat_invite_link` JSON.
        """
    async def create_forum_topic(self, /, chat_id: SupportsIndex, name: str, icon_color: SupportsIndex | None = None, icon_custom_emoji_id: SupportsIndex | None = None) -> str | None:
        """
        Create a topic in a forum; the reply's `forum_topic_created`
        service message as schema `message` JSON (`None` if the reply
        carried none).
        """
    async def create_group(self, /, title: str, user_ids: SupportsGetItem[int, SupportsIndex]) -> str:
        """
        Create a basic group with the given users. Returns it as `chat` JSON.
        """
    async def create_story_album(self, /, chat_id: SupportsIndex, title: str, story_ids: SupportsGetItem[int, SupportsIndex]) -> str:
        """
        Create a story album holding some of a chat's profile stories, as
        schema `story_album` JSON.
        """
    async def delete_bot_commands(self, /, scope_json: str, language_code: str = ...) -> bool:
        """
        Remove the bot's command list for a scope and language.
        """
    async def delete_channel(self, /, chat_id: SupportsIndex) -> None:
        """
        Delete a channel or supergroup the account owns.
        """
    async def delete_chat_admin_invite_links(self, /, chat_id: SupportsIndex, admin_id: SupportsIndex) -> bool:
        """
        Delete every revoked invite link an admin made in a chat.
        """
    async def delete_chat_invite_link(self, /, chat_id: SupportsIndex, invite_link: str) -> bool:
        """
        Delete a revoked invite link of a chat.
        """
    async def delete_chat_photo(self, /, chat_id: SupportsIndex) -> None:
        """
        Remove the photo of a group or channel; a user raises `ValueError`.
        """
    async def delete_contacts(self, /, user_ids: SupportsGetItem[int, SupportsIndex]) -> str:
        """
        Remove users from the account's contacts. Returns the removed users
        as a JSON array of `user` (empty when none was a contact).
        """
    async def delete_forum_topic(self, /, chat_id: SupportsIndex, topic_id: SupportsIndex) -> None:
        """
        Delete a forum topic with all its messages. Telegram deletes a
        large topic in batches, so the request repeats until nothing is
        left.
        """
    async def delete_messages(self, /, chat_id: SupportsIndex, message_ids: SupportsGetItem[int, SupportsIndex], revoke: bool = True) -> int:
        """
        Delete messages; returns the number actually deleted. `revoke`
        deletes them for everyone in private chats and basic groups;
        channel and supergroup deletions always are.
        """
    async def delete_profile_photos(self, /, photo_ids: SupportsGetItem[int, str]) -> bool:
        """
        Delete the account's profile photos by their photo file ids.
        """
    async def delete_stories(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex]) -> list[int]:
        """
        Delete stories; returns the ids that were deleted.
        """
    async def delete_story_album(self, /, chat_id: SupportsIndex, album_id: SupportsIndex) -> bool:
        """
        Delete a story album (its stories stay).
        """
    async def delete_user_history(self, /, chat_id: SupportsIndex, user_id: SupportsIndex) -> bool:
        """
        Delete every message a user sent in a supergroup. True when
        anything was deleted.
        """
    async def download_chunk(self, /, file_id: str, chunk_offset: SupportsIndex = 0, chunk_size: SupportsIndex = 524288) -> Any:
        """
        One chunk of a file_id's media, for streaming downloads
        (`Client.get_file`). `chunk_offset` counts `chunk_size` chunks from
        the start; MTProto requires the size to be a power of two between
        4 KiB and 512 KiB, and anything else is an error.
        """
    async def download_media(self, /, file_id: str, file_path: str | None = None) -> Any:
        """
        Download the media a file_id points at. With `file_path` the file is
        written there and the path returned; without it the bytes are
        returned (Pyrogram's `in_memory=True`).
        """
    async def edit_chat_invite_link(self, /, chat_id: SupportsIndex, invite_link: str, name: str | None = None, expire_date: SupportsIndex | None = None, member_limit: SupportsIndex | None = None, creates_join_request: bool | None = None, revoked: bool = False) -> str:
        """
        Edit an invite link of a chat, or with `revoked` revoke it. Returns
        the resulting link (the replacement, for a revoked primary link) as
        `chat_invite_link` JSON.
        """
    async def edit_forum_topic(self, /, chat_id: SupportsIndex, topic_id: SupportsIndex, name: str | None = None, icon_custom_emoji_id: SupportsIndex | None = None, closed: bool | None = None, hidden: bool | None = None) -> None:
        """
        Rename, re-icon, close, reopen, hide or unhide a forum topic; the
        fields left `None` stay as they are.
        """
    async def edit_inline_message(self, /, inline_message_id: str, text: str | None = None, entities_json: str | None = None, link_preview: bool = True, media: Any | None = None, media_json: str | None = None, thumb: Any | None = None, reply_markup_json: str | None = None, invert_media: bool = False, web_page_json: str | None = None) -> bool:
        """
        Edit a message sent through inline mode, on the DC its id names:
        its text (or caption) with `entities_json`, its media (as in
        `edit_message_media`), and its inline keyboard; `invert_media` shows
        a caption above the media (or the link preview above the text), and
        `web_page_json` picks a text's link preview (see [`web_page_media`]).
        Returns whether Telegram applied the edit.
        """
    async def edit_message_media(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, media: Any, media_json: str, thumb: Any | None = None, caption: str | None = None, entities_json: str | None = None, reply_markup_json: str | None = None) -> str:
        """
        Replace a message's media; returns the edited message JSON.

        `media` is a local path, raw bytes, an HTTP(S) URL or a `file_id`;
        `media_json` is the `InputMedia*` descriptor (kind, dimensions,
        duration, `has_spoiler`, `show_caption_above_media`, performer/title,
        `file_name`). A `caption`
        of `None` keeps the original caption; `""` clears it.
        """
    async def edit_message_reply_markup(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, reply_markup_json: str | None = None) -> str:
        """
        Edit only the reply markup of a message; returns the edited message
        JSON.
        """
    async def edit_message_text(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, text: str, link_preview: bool = True, reply_markup_json: str | None = None, entities_json: str | None = None, invert_media: bool = False, web_page_json: str | None = None) -> str:
        """
        Edit the text (or caption) of an existing message; `invert_media`
        shows a caption above the media (or the link preview above the
        text), and `web_page_json` picks the link preview (see
        [`web_page_media`]). Returns the edited message JSON.
        """
    async def edit_story(self, /, chat_id: SupportsIndex, story_id: SupportsIndex, media: Any | None = None, thumb: Any | None = None, meta_json: str | None = None, caption: str | None = None, entities_json: str | None = None, privacy_json: str | None = None, areas_json: str | None = None, music_file_id: str | None = None) -> str | None:
        """
        Edit a story: its media (`(media, thumb, meta_json)` as in
        `send_story`), its caption (`caption` with `entities_json`; an
        empty one removes it) or who may see it (`privacy_json`). What is
        left `None` stays; `areas_json` replaces the clickable areas and
        `music_file_id` the audio. Returns the story as schema `story` JSON.
        """
    def export_auth_key(self, /) -> tuple[int, bytes] | None:
        """
        The home DC and its permanent auth key, for exporting the session;
        `None` before the session has a key.
        """
    async def export_chat_invite_link(self, /, chat_id: SupportsIndex) -> str:
        """
        Replace a chat's primary invite link with a new one, revoking the
        old; returns the new link.
        """
    async def export_story_link(self, /, chat_id: SupportsIndex, story_id: SupportsIndex) -> str:
        """
        The t.me link of a public story.
        """
    async def forward_messages(self, /, chat_id: SupportsIndex, from_chat_id: SupportsIndex, message_ids: SupportsGetItem[int, SupportsIndex], disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, message_thread_id: SupportsIndex | None = None) -> str:
        """
        Forward messages from one chat to another. Returns the forwarded
        messages as a JSON array of `message`; `message_thread_id` posts
        them in a forum topic.
        """
    async def get_album_stories_page(self, /, chat_id: SupportsIndex, album_id: SupportsIndex, offset: SupportsIndex = 0, limit: SupportsIndex = 100) -> str:
        """
        One page of the stories in an album, in the album's order, as
        `{"count", "stories"}` JSON; the next page starts at `offset` (a
        position in the album).
        """
    async def get_all_stories_page(self, /, hidden: bool = False, next: bool = False, state: str | None = None) -> str:
        """
        One page of the stories of every chat the account follows (with
        `hidden`, of the chats whose stories it hid), as `{"state",
        "has_more", "count", "chats", "stealth_mode"}` JSON. The next page
        passes `next` with the previous `state`.
        """
    async def get_available_reactions(self, /) -> str:
        """
        Every emoji reaction Telegram offers, as a JSON list of
        `{"emoji", "title", "is_premium", "is_active"}`.
        """
    async def get_bot_commands(self, /, scope_json: str, language_code: str = ...) -> str:
        """
        The bot's command list for a scope and language, as a JSON array of
        `{"command", "description"}`.
        """
    async def get_bot_default_privileges(self, /, for_channels: bool = False) -> str | None:
        """
        The admin rights the bot suggests for groups (or channels), as
        `privileges` JSON, or `None` when none are set.
        """
    async def get_chat(self, /, chat_id: SupportsIndex) -> str:
        """
        Full chat information as `chat` JSON: the `peer_json` fields plus
        `dc_id`, `bio` (users), `description`, `members_count`,
        `invite_link`, `has_protected_content`, `sticker_set_name`,
        `can_set_sticker_set`, `linked_chat` (groups/channels) and
        `pinned_message_id` (the Python layer fetches that message).
        """
    async def get_chat_admin_invite_links(self, /, chat_id: SupportsIndex, admin_id: SupportsIndex, revoked: bool = False, limit: SupportsIndex = 100, offset_date: SupportsIndex | None = None, offset_link: str | None = None) -> str:
        """
        One page of the invite links an admin made in a chat, as
        `{"count", "invite_links"}` JSON. The next page starts after the
        previous page's last link (its date and URL).
        """
    async def get_chat_admins_with_invite_links(self, /, chat_id: SupportsIndex) -> str:
        """
        The admins of a chat who made invite links, with their link counts,
        as a JSON array of `chat_admin_with_invite_links`.
        """
    async def get_chat_event_log(self, /, chat_id: SupportsIndex, query: str = ..., offset_id: SupportsIndex = 0, limit: SupportsIndex = 100, filter_json: str | None = None, user_ids: SupportsGetItem[int, SupportsIndex] | None = None) -> str:
        """
        One page of a supergroup's or channel's admin log as a JSON array of
        `chat_event`, newest first, below event `offset_id` (0: from the
        newest). `filter_json` is a `ChatEventFilter`'s event kinds, and
        `user_ids` the admins whose actions to list.
        """
    async def get_chat_history(self, /, chat_id: SupportsIndex, limit: SupportsIndex = 100, offset: SupportsIndex = 0, offset_id: SupportsIndex = 0, offset_date: SupportsIndex = 0) -> str:
        """
        One page of a chat's history as a JSON array of `message`, newest
        first; the Python layer does the paging. `offset` is the wire's
        `add_offset`, `offset_date` a unix timestamp.
        """
    async def get_chat_history_count(self, /, chat_id: SupportsIndex) -> int:
        """
        The number of messages in a chat, read off a one-message
        `messages.getHistory` page. A `messages.messages` reply has no count
        field, so its page length is used (as Pyrogram does).
        """
    async def get_chat_invite_importers(self, /, chat_id: SupportsIndex, invite_link: str | None = None, requested: bool = False, query: str | None = None, limit: SupportsIndex = 100, offset_date: SupportsIndex = 0, offset_user: SupportsIndex | None = None) -> str:
        """
        One page of the users who joined a chat (by `invite_link`, or by any
        link), or with `requested` who asked to join, as
        `{"count", "joiners"}` JSON. The next page starts after the previous
        page's last joiner (their join date and user id).
        """
    async def get_chat_invite_link(self, /, chat_id: SupportsIndex, invite_link: str) -> str:
        """
        One invite link of a chat as `chat_invite_link` JSON.
        """
    async def get_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex) -> str:
        """
        One chat member as `chat_member` JSON (status, user, privileges).
        """
    async def get_chat_members(self, /, chat_id: SupportsIndex, query: str = ..., filter: str = ..., offset: SupportsIndex = 0, limit: SupportsIndex = 200) -> str:
        """
        One page of chat members as `{total, members}` JSON. `filter` is a
        `ChatMembersFilter` value; `query` narrows the search, banned and
        restricted filters. Basic groups have no server-side filtering:
        they list every member, paged here.
        """
    async def get_chat_members_count(self, /, chat_id: SupportsIndex) -> int:
        """
        Number of members in a chat.
        """
    async def get_chat_menu_button(self, /, chat_id: SupportsIndex | None = None) -> str:
        """
        The bot's menu button in one private chat, or (no `chat_id`) the
        default, as `{"type", "text"?, "url"?}` JSON.
        """
    async def get_chat_online_count(self, /, chat_id: SupportsIndex) -> int:
        """
        How many members of a chat are online.
        """
    async def get_chat_photos_count(self, /, chat_id: SupportsIndex) -> int:
        """
        How many profile photos a user has, or how many photo changes a
        group or channel had.
        """
    async def get_chats_to_send_stories(self, /) -> str:
        """
        The channels the account may post stories in, as a JSON array of
        `chat`.
        """
    async def get_common_chats(self, /, user_id: SupportsIndex) -> str:
        """
        The groups and channels the account shares with a user, as a JSON
        array of `chat`; anything but a user raises `ValueError`.
        """
    async def get_contacts(self, /) -> str:
        """
        The account's contacts as a JSON array of `user`.
        """
    async def get_custom_emoji_stickers(self, /, custom_emoji_ids: SupportsGetItem[int, SupportsIndex]) -> str:
        """
        The stickers behind custom emoji ids, as a JSON array of `sticker`.
        """
    async def get_default_emoji_statuses(self, /) -> str:
        """
        Telegram's suggested emoji statuses, as a JSON array of
        `{"custom_emoji_id", "until_date"}`.
        """
    async def get_dialogs(self, /, offset_date: SupportsIndex = 0, offset_id: SupportsIndex = 0, offset_peer_id: SupportsIndex | None = None, limit: SupportsIndex = 100) -> str:
        """
        One page of the dialog list as a JSON array of `dialog`, newest
        first; the Python layer does the paging. `offset_peer_id` is the
        marked id of the peer the page starts at (`None`: the beginning).
        """
    async def get_dialogs_count(self, /, pinned_only: bool = False) -> int:
        """
        The number of dialogs (only pinned ones with `pinned_only`). A
        `messages.dialogs` reply has no count field, so its page length is
        used (as Pyrogram does).
        """
    async def get_discussion_message(self, /, chat_id: SupportsIndex, message_id: SupportsIndex) -> str:
        """
        The discussion-group copy of a channel post (where its comments
        thread starts), as `message` JSON.
        """
    async def get_discussion_replies(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, offset: SupportsIndex = 0, limit: SupportsIndex = 100) -> str:
        """
        One page of the replies to a message (a channel post's comments) as
        `{"count", "messages"}` JSON, newest first, skipping `offset`.
        """
    async def get_forum_topics(self, /, chat_id: SupportsIndex, query: str | None = None, limit: SupportsIndex = 100, offset_date: SupportsIndex = 0, offset_id: SupportsIndex = 0, offset_topic: SupportsIndex = 0) -> str:
        """
        One page of a forum's topics, most recently active first, as
        `{"count", "topics"}` JSON (`topics` of schema `forum_topic`). The
        next page starts after the previous page's last topic: its top
        message's date and id, and its own id.
        """
    async def get_forum_topics_by_id(self, /, chat_id: SupportsIndex, topic_ids: SupportsGetItem[int, SupportsIndex]) -> str:
        """
        Some of a forum's topics by id, as `{"count", "topics"}` JSON
        (`topics` of schema `forum_topic`, a deleted one with only its id).
        """
    async def get_game_high_scores(self, /, user_id: SupportsIndex, chat_id: SupportsIndex, message_id: SupportsIndex) -> str:
        """
        The high scores around a user's in the game of a message, as a JSON
        array of `{"user", "score", "position"}`.
        """
    async def get_me(self, /) -> str:
        """
        User JSON for the logged-in account.
        """
    async def get_messages(self, /, chat_id: SupportsIndex, message_ids: SupportsGetItem[int, SupportsIndex] | None = None, reply_to_message_ids: SupportsGetItem[int, SupportsIndex] | None = None) -> str:
        """
        Fetch messages as a JSON array of `message`: those in `message_ids`,
        or else the messages that `reply_to_message_ids` reply to.
        """
    async def get_nearby_chats(self, /, latitude: SupportsFloat | SupportsIndex, longitude: SupportsFloat | SupportsIndex) -> str:
        """
        The groups near a location, as a JSON list of `chat` objects with
        their `distance` in meters.
        """
    async def get_password_hint(self, /) -> str | None:
        """
        The hint of the pending 2FA password, if any.
        """
    async def get_peer_stories(self, /, chat_id: SupportsIndex) -> str:
        """
        The stories a chat has up right now, as `{"max_read_id",
        "stories"}` JSON (`stories` of schema `story`).
        """
    async def get_send_as_chats(self, /, chat_id: SupportsIndex) -> str:
        """
        The identities the account can send as in a chat, as a JSON list of
        `chat` objects.
        """
    async def get_sticker_set_name(self, /, set_id: SupportsIndex, access_hash: SupportsIndex) -> str:
        """
        The short name of the sticker set `(set_id, access_hash)` names.
        """
    async def get_stories_by_id(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex]) -> str:
        """
        Stories of a chat by id, as `{"count", "stories"}` JSON (`stories`
        of schema `story`; a deleted one keeps only its id).
        """
    async def get_stories_max_ids(self, /, chat_ids: SupportsGetItem[int, SupportsIndex]) -> list[int | None]:
        """
        The id of the latest story of each chat (`None` for none), in the
        order asked.
        """
    async def get_stories_page(self, /, chat_id: SupportsIndex, archive: bool = False, offset_id: SupportsIndex = 0, limit: SupportsIndex = 100) -> str:
        """
        One page of a chat's stories kept on its profile, or with `archive`
        of every story it posted (own chats only), newest first, as
        `{"count", "stories"}` JSON. The next page starts before
        `offset_id`.
        """
    async def get_stories_views(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex]) -> str:
        """
        The current view counts of some stories, as a JSON list of schema
        `story_views` in the order asked.
        """
    async def get_story_albums(self, /, chat_id: SupportsIndex) -> str:
        """
        A chat's story albums, as a JSON list of schema `story_album`.
        """
    async def get_story_reactions_page(self, /, chat_id: SupportsIndex, story_id: SupportsIndex, reaction_json: str | None = None, forwards_first: bool = False, offset: str | None = None, limit: SupportsIndex = 100) -> str:
        """
        One page of who reacted to a story (one reaction only, with
        `reaction_json`), as `{"count", "interactions", "next_offset"}`
        JSON; the next page starts at `next_offset`.
        """
    async def get_story_views_page(self, /, chat_id: SupportsIndex, story_id: SupportsIndex, query: str | None = None, only_contacts: bool = False, reactions_first: bool = False, forwards_first: bool = False, offset: str = ..., limit: SupportsIndex = 100) -> str:
        """
        One page of who saw one of the account's stories (and who forwarded
        or reposted it), as `{"count", "views_count", "forwards_count",
        "reactions_count", "interactions", "next_offset"}` JSON. `query`
        filters by name; the next page starts at `next_offset`.
        """
    async def get_user_photos(self, /, user_id: SupportsIndex, offset: SupportsIndex = 0, limit: SupportsIndex = 100) -> str:
        """
        One page of a user's profile photos as `{"count", "photos"}` JSON,
        newest first, skipping `offset`.
        """
    async def get_users(self, /, user_ids: SupportsGetItem[int, SupportsIndex]) -> str:
        """
        Fetch one or more users by marked id; returns a JSON array of `user`.
        """
    async def hide_all_chat_join_requests(self, /, chat_id: SupportsIndex, approved: bool, invite_link: str | None = None) -> None:
        """
        Approve or decline every pending request to join a chat, or only
        those made through `invite_link`.
        """
    async def hide_chat_join_request(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, approved: bool) -> None:
        """
        Approve or decline one user's request to join a chat.
        """
    async def increment_story_views(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex]) -> bool:
        """
        Count a view of stories the account watched (one call per story
        shown, as Telegram's apps do).
        """
    async def is_authorized(self, /) -> bool:
        """
        True if the session has a signed-in account.
        """
    async def join_chat(self, /, chat_id: SupportsIndex | None = None, invite_hash: str | None = None) -> str:
        """
        Join a public supergroup or channel by id, or any chat by the hash of
        an invite link. Returns the chat as `chat` JSON.
        """
    async def leave_chat(self, /, chat_id: SupportsIndex, delete: bool = False) -> None:
        """
        Leave a group or channel; for a basic group `delete` also clears the
        dialog's history. A user raises `ValueError`.
        """
    async def mark_chat_unread(self, /, chat_id: SupportsIndex) -> bool:
        """
        Mark a dialog as unread.
        """
    async def next_update(self, /) -> Any | None:
        """
        Wait for the next update and return its envelope as a dict (built
        directly, not via JSON), or `None` once `stop()` has been called.

        Besides the schema fields, the envelope carries the update as raw TL
        for raw handlers: `raw` (the serialized update) and `users`/`chats`
        (the serialized peers it arrived with).
        """
    async def pin_chat_message(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, disable_notification: bool = False, both_sides: bool = False) -> str | None:
        """
        Pin a message in a chat. In private chats it is pinned for both
        sides only with `both_sides`. Returns the service message announcing
        the pin as JSON (schema `message`), or `None` when Telegram sends
        none.
        """
    async def promote_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, privileges_json: str) -> None:
        """
        Promote or demote a member. `privileges_json` is a pyrogram
        `ChatPrivileges` object (all false == demote).
        """
    async def raw_invoke(self, /, request: SupportsGetItem[int, SupportsIndex]) -> tuple[int, bytes]:
        """
        Invoke a serialized raw TL request (constructor id + params, as
        `pyrogram.raw` objects write it) on the home DC; returns the
        response's constructor id and body bytes.
        """
    async def read_chat_history(self, /, chat_id: SupportsIndex, max_id: SupportsIndex = 0) -> None:
        """
        Mark a chat's messages read up to `max_id` (0: all of them).
        """
    async def read_stories(self, /, chat_id: SupportsIndex, max_id: SupportsIndex) -> list[int]:
        """
        Mark a chat's stories up to `max_id` as seen; returns the ids that
        were newly marked.
        """
    async def recover_password(self, /, recovery_code: str) -> str:
        """
        Sign in with the 2FA recovery code e-mailed by
        `send_recovery_code`. Returns the user as `user` JSON.
        """
    async def reorder_story_albums(self, /, chat_id: SupportsIndex, album_ids: SupportsGetItem[int, SupportsIndex]) -> bool:
        """
        Set the order of a chat's story albums.
        """
    async def report_stories(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex], option: SupportsGetItem[int, SupportsIndex] = ..., message: str = ...) -> str:
        """
        Report stories. Telegram answers with the options to choose from
        (call again with the chosen `option`), a request for a comment
        (`message`), or that the report is done; as schema `report_result`
        JSON.
        """
    async def resend_code(self, /, phone_number: str, phone_code_hash: str) -> str:
        """
        Ask for the login code again, the way the last reply's `next_type`
        said. Returns the sent code as `send_code` does.
        """
    async def resolve_peer(self, /, chat_id: SupportsIndex) -> str:
        """
        Resolve a marked (Bot API) chat id into `InputPeer` fields as JSON
        (peer kind, bare id, access hash), for building raw requests.
        Raises `PEER_ID_INVALID` when Telegram does not know the peer.
        """
    async def resolve_username(self, /, username: str) -> str | None:
        """
        Resolve a username (without the @) into chat JSON, or `None` if it
        is not taken.
        """
    async def restrict_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, permissions_json: str, until_date: SupportsIndex | None = None) -> str:
        """
        Restrict a member. `permissions_json` is a pyrogram `ChatPermissions`
        object (true == allowed). Returns the chat as `chat` JSON.
        """
    async def save_file(self, /, media: Any, file_name: str | None = None, progress: Any | None = None) -> bytes:
        """
        Upload a local path or bytes and return the serialized raw
        `InputFile` (constructor id first) that raw requests take.
        `progress(read, total)` is called once per part (see
        `ProgressReader`).
        """
    async def search_global(self, /, query: str = ..., filter: str = ..., offset_date: SupportsIndex = 0, offset_chat_id: SupportsIndex | None = None, offset_id: SupportsIndex = 0, limit: SupportsIndex = 100) -> str:
        """
        One page of a search across every chat as `{"count", "messages"}`
        JSON, newest first. The next page starts after the previous page's
        last message: its date (`offset_date`), chat and id.
        """
    async def search_messages(self, /, chat_id: SupportsIndex, query: str = ..., filter: str = ..., offset: SupportsIndex = 0, limit: SupportsIndex = 100, from_user: SupportsIndex | None = None) -> str:
        """
        One page of a chat's search results as `{"count", "messages"}`
        JSON, newest first; `filter` is a `MessagesFilter` value and
        `from_user` limits the results to one sender.
        """
    async def search_stories_page(self, /, hashtag: str | None = None, chat_id: SupportsIndex | None = None, offset: str = ..., limit: SupportsIndex = 100) -> str:
        """
        One page of public stories with a hashtag or cashtag (in one chat
        only, with `chat_id`), as `{"count", "stories", "next_offset"}` JSON;
        the next page starts at `next_offset`.
        """
    async def send_animation(self, /, chat_id: SupportsIndex, animation: Any, caption: str = "", unsave: bool = False, entities_json: str | None = None, has_spoiler: bool = False, duration: SupportsFloat | SupportsIndex = 0.0, width: SupportsIndex = 0, height: SupportsIndex = 0, thumb: Any | None = None, file_name: str | None = None, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None, progress: Any | None = None) -> str:
        """
        Send an animation (GIF). Returns the sent message JSON (schema `message`).
        """
    async def send_audio(self, /, chat_id: SupportsIndex, audio: Any, caption: str = "", entities_json: str | None = None, duration: SupportsIndex = 0, performer: str | None = None, title: str | None = None, thumb: Any | None = None, file_name: str | None = None, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None, progress: Any | None = None) -> str:
        """
        Send an audio file. Returns the sent message JSON (schema `message`).
        """
    async def send_cached_media(self, /, chat_id: SupportsIndex, file_id: str, caption: str = "", entities_json: str | None = None, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None) -> str:
        """
        Send media already on Telegram's servers by `file_id`, whatever its
        type; thumbnail and chat-photo ids are refused as download-only.
        Returns the sent message JSON.
        """
    async def send_chat_action(self, /, chat_id: SupportsIndex, action: str) -> bool:
        """
        Broadcast a chat action ("typing", "upload_photo", ...) named by a
        `ChatAction`. Returns `True` on success.
        """
    async def send_code(self, /, phone_number: str) -> str:
        """
        Request the login code for a user account (`auth.sendCode`).
        Returns `{"phone_code_hash", "type", "next_type", "timeout"}` JSON.
        """
    async def send_contact(self, /, chat_id: SupportsIndex, phone_number: str, first_name: str, last_name: str | None = None, vcard: str | None = None, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None) -> str:
        """
        Send a phone contact. Returns the sent message JSON.
        """
    async def send_dice(self, /, chat_id: SupportsIndex, emoji: str = "🎲", disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None) -> str:
        """
        Send an animated dice with the given emoji; Telegram rolls the value.
        Returns the sent message JSON, value included.
        """
    async def send_document(self, /, chat_id: SupportsIndex, document: Any, thumb: Any | None = None, file_name: str | None = None, caption: str = "", entities_json: str | None = None, force_document: bool = False, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None, progress: Any | None = None) -> str:
        """
        Send a file as a document. `force_document` keeps Telegram from
        rendering it as another media kind. Returns the sent message JSON.
        """
    async def send_game(self, /, chat_id: SupportsIndex, game_short_name: str, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None) -> str:
        """
        Send one of this bot's games by short name (bots only). Returns the
        sent message JSON.
        """
    async def send_location(self, /, chat_id: SupportsIndex, latitude: SupportsFloat | SupportsIndex, longitude: SupportsFloat | SupportsIndex, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None) -> str:
        """
        Send a point on the map. Returns the sent message JSON.
        """
    async def send_media_group(self, /, chat_id: SupportsIndex, items: SupportsGetItem[int, tuple[Any, Any | None, str]], disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None) -> str:
        """
        Send an album. `items` holds one `(media, thumb, meta_json)` tuple
        per member; `meta_json` is the `InputMedia*` descriptor (`kind` of
        photo/video/audio/document, `has_spoiler`, dimensions/duration,
        `supports_streaming`, performer/title, `file_name`, `caption`,
        `entities_json`). Returns the sent messages as a JSON list, in order.
        """
    async def send_message(self, /, chat_id: SupportsIndex, text: str, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, link_preview: bool = True, reply_markup_json: str | None = None, entities_json: str | None = None, web_page_json: str | None = None) -> str:
        """
        Send a text message with the entities the Python layer parsed;
        `web_page_json` picks its link preview (see [`web_page_media`]).
        Returns the sent message JSON.
        """
    async def send_photo(self, /, chat_id: SupportsIndex, photo: Any, file_name: str | None = None, caption: str = "", has_spoiler: bool = False, ttl_seconds: SupportsIndex | None = None, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None, entities_json: str | None = None, progress: Any | None = None) -> str:
        """
        Send a photo from a local path, raw bytes (uploaded as `file_name`),
        an HTTP(S) URL or a photo `file_id`. Returns the sent message JSON.
        """
    async def send_poll(self, /, chat_id: SupportsIndex, question: str, options_json: str, is_anonymous: bool = True, quiz: bool = False, allows_multiple_answers: bool = False, correct_option_id: SupportsIndex | None = None, solution: str | None = None, solution_entities_json: str | None = None, open_period: SupportsIndex | None = None, close_date: SupportsIndex | None = None, is_closed: bool = False, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None) -> str:
        """
        Send a poll. `options_json` is the JSON list of answer texts;
        `correct_option_id` is a 0-based option index; `solution` and
        `solution_entities_json` are the quiz explanation; `close_date` is a
        unix timestamp. Option counts and lengths are left to Telegram to
        validate. Returns the sent message JSON.
        """
    async def send_reaction(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, reactions_json: str | None = None, big: bool = False, add_to_recent: bool = False) -> bool:
        """
        Set the account's reactions on a message: `reactions_json` lists
        them (`{"emoji"}` or `{"custom_emoji_id"}`), and none (or an empty
        list) retracts ours. Returns `True` on success.
        """
    async def send_recovery_code(self, /) -> str:
        """
        E-mail a 2FA recovery code; returns the e-mail address pattern it
        went to.
        """
    async def send_sticker(self, /, chat_id: SupportsIndex, sticker: Any, file_name: str | None = None, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None, progress: Any | None = None) -> str:
        """
        Send a static `.webp` or animated `.tgs` sticker. Returns the sent
        message JSON.
        """
    async def send_story(self, /, chat_id: SupportsIndex, media: Any, thumb: Any | None, meta_json: str, privacy_json: str, period: SupportsIndex | None = None, pinned: bool = True, protect_content: bool = False, areas_json: str | None = None, music_file_id: str | None = None, album_ids: SupportsGetItem[int, SupportsIndex] | None = None, forward_from_chat_id: SupportsIndex | None = None, forward_from_story_id: SupportsIndex | None = None, forward_modified: bool = False) -> str | None:
        """
        Post a story as the account or a channel it may post in.
        `(media, thumb, meta_json)` is the `InputMediaPhoto`/`InputMediaVideo`
        descriptor (with its caption), `privacy_json` who may see it, and
        `period` how many seconds it stays up. Returns the story as schema
        `story` JSON (`None` if the reply carried none). `areas_json` lists
        its clickable areas, `music_file_id` the audio it plays, `album_ids`
        the albums it joins; `forward_from_chat_id` and
        `forward_from_story_id` make it a repost (`forward_modified` when
        its caption or areas changed).
        """
    async def send_story_message(self, /, chat_id: SupportsIndex, from_chat_id: SupportsIndex, story_id: SupportsIndex, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None) -> str:
        """
        Share a story of `from_chat_id` in a chat, as a message. Returns the
        sent message JSON.
        """
    async def send_story_reaction(self, /, chat_id: SupportsIndex, story_id: SupportsIndex, reaction_json: str | None = None, add_to_recent: bool = True) -> None:
        """
        React to a story (`reaction_json` `{"emoji"}` or
        `{"custom_emoji_id"}`), or take the reaction back (`None`).
        """
    async def send_venue(self, /, chat_id: SupportsIndex, latitude: SupportsFloat | SupportsIndex, longitude: SupportsFloat | SupportsIndex, title: str, address: str, foursquare_id: str = "", foursquare_type: str = "", disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None) -> str:
        """
        Send a venue. Returns the sent message JSON.
        """
    async def send_video(self, /, chat_id: SupportsIndex, video: Any, caption: str = "", entities_json: str | None = None, has_spoiler: bool = False, ttl_seconds: SupportsIndex | None = None, duration: SupportsFloat | SupportsIndex = 0.0, width: SupportsIndex = 0, height: SupportsIndex = 0, thumb: Any | None = None, file_name: str | None = None, supports_streaming: bool = True, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None, progress: Any | None = None) -> str:
        """
        Send a video. Returns the sent message JSON (schema `message`).
        """
    async def send_video_note(self, /, chat_id: SupportsIndex, video_note: Any, duration: SupportsIndex = 0, length: SupportsIndex = 1, thumb: Any | None = None, file_name: str | None = None, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None, progress: Any | None = None) -> str:
        """
        Send a round video note, `length` pixels square. URLs are rejected.
        Returns the sent message JSON.
        """
    async def send_voice(self, /, chat_id: SupportsIndex, voice: Any, caption: str = "", entities_json: str | None = None, duration: SupportsIndex = 0, disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, send_options: str | None = None, reply_markup_json: str | None = None, progress: Any | None = None) -> str:
        """
        Send a voice note. Returns the sent message JSON (schema `message`).
        """
    async def send_vote(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, options: SupportsGetItem[int, SupportsGetItem[int, SupportsIndex]]) -> str | None:
        """
        Vote in a poll with the given options' data (none retracts the
        vote). Returns the updated poll as `poll` JSON, or `None` when the
        reply carries no poll.
        """
    async def set_administrator_title(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, title: str) -> None:
        """
        Set the custom title of a supergroup owner or administrator, keeping
        their rights; anyone else raises `ValueError`.
        """
    async def set_bot_commands(self, /, commands_json: str, scope_json: str, language_code: str = ...) -> bool:
        """
        Set the bot's command list (`[{"command", "description"}]`) for a
        scope and language.
        """
    async def set_bot_default_privileges(self, /, privileges_json: str, for_channels: bool = False) -> bool:
        """
        Set the admin rights the bot suggests when added to groups, or with
        `for_channels` to channels (`privileges_json` is a pyrogram
        `ChatPrivileges` object).
        """
    async def set_chat_description(self, /, chat_id: SupportsIndex, description: str) -> None:
        """
        Set the description of a group or channel; a user raises
        `ValueError`.
        """
    async def set_chat_menu_button(self, /, chat_id: SupportsIndex | None, button_json: str) -> None:
        """
        Set the bot's menu button in one private chat, or (no `chat_id`) the
        default for every chat.
        """
    async def set_chat_permissions(self, /, chat_id: SupportsIndex, permissions_json: str) -> str:
        """
        Set the default member permissions of a group (`permissions_json` is
        a pyrogram `ChatPermissions` object). Returns the chat as `chat` JSON.
        """
    async def set_chat_photo(self, /, chat_id: SupportsIndex, photo: Any | None = None, video: Any | None = None, video_start_ts: SupportsFloat | SupportsIndex | None = None) -> None:
        """
        Set the photo (or animated video) of a group or channel. `photo` is a
        local path, bytes or a photo file_id; `video` a local path or bytes.
        A user raises `ValueError`.
        """
    async def set_chat_protected_content(self, /, chat_id: SupportsIndex, enabled: bool) -> None:
        """
        Turn forwarding and saving protection of a chat's content on or off.
        """
    async def set_chat_title(self, /, chat_id: SupportsIndex, title: str) -> None:
        """
        Rename a group or channel; a user raises `ValueError`.
        """
    async def set_chat_username(self, /, chat_id: SupportsIndex, username: str) -> bool:
        """
        Set (or, with an empty string, remove) the public username of a
        supergroup or channel; users and basic groups raise `ValueError`.
        """
    async def set_chats_folder(self, /, chat_ids: SupportsGetItem[int, SupportsIndex], folder_id: SupportsIndex) -> None:
        """
        Move dialogs to a folder: 1 is the archive, 0 the main list.
        """
    async def set_emoji_status(self, /, custom_emoji_id: SupportsIndex | None = None, until_date: SupportsIndex | None = None) -> None:
        """
        Set the account's emoji status (a custom emoji id, optionally until
        a date), or with no emoji clear it.
        """
    async def set_game_score(self, /, user_id: SupportsIndex, score: SupportsIndex, chat_id: SupportsIndex, message_id: SupportsIndex, force: bool = False, edit_message: bool = True) -> str | None:
        """
        Set a user's score in the game of a message. Returns the edited game
        message as `message` JSON, or `None` when the message was not edited.
        """
    async def set_profile_photo(self, /, photo: Any | None = None, video: Any | None = None) -> bool:
        """
        Upload a new profile photo (or animated video) for the account; each
        is a local path or bytes.
        """
    async def set_send_as_chat(self, /, chat_id: SupportsIndex, send_as_chat_id: SupportsIndex) -> bool:
        """
        Choose the default identity (user or channel) the account sends as
        in a chat.
        """
    async def set_slow_mode(self, /, chat_id: SupportsIndex, seconds: SupportsIndex) -> None:
        """
        Set a supergroup's slow-mode delay in seconds (0 turns it off).
        """
    async def set_username(self, /, username: str) -> None:
        """
        Set the account's username (an empty one removes it).
        """
    async def sign_in_bot(self, /, token: str) -> str | None:
        """
        Sign in as a bot. Returns the bot user JSON, or None if already signed in.
        """
    async def sign_in_user(self, /, phone_number: str, phone_code_hash: str, phone_code: str) -> str:
        """
        Submit the login code. Returns `{"status": "signed_in", "user": {…}}`
        or, for an unregistered number, `{"status": "sign_up_required",
        "terms": {…}|null}`. A 2FA-protected account raises
        `SESSION_PASSWORD_NEEDED`; continue with `check_password`.
        """
    async def sign_out(self, /) -> None:
        """
        Log out of the current account; the Python layer removes the session
        file.
        """
    async def sign_up(self, /, phone_number: str, phone_code_hash: str, first_name: str, last_name: str = ...) -> str:
        """
        Register a new account for a phone number whose code was sent.
        Returns the new user as `user` JSON.
        """
    async def start_updates(self, /, catch_up: bool) -> None:
        """
        Begin pumping updates. `catch_up` also processes updates received while offline.
        """
    async def stop(self, /, updates_only: bool = False) -> None:
        """
        Cancel any in-flight `next_update`, sync update state, close connections.
        `updates_only` leaves the sender pool alive so in-flight handler calls
        (e.g. replies) can still complete while the dispatcher drains.
        """
    async def stop_poll(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, poll_id: SupportsIndex, reply_markup_json: str | None = None) -> str | None:
        """
        Close a poll (`poll_id` is its id), optionally swapping the
        message's inline keyboard. Returns the final poll as `poll` JSON, or
        `None` when the reply carries no poll.
        """
    async def toggle_all_stories_hidden(self, /, hidden: bool) -> bool:
        """
        Hide the whole story list from the chat list, or show it again.
        """
    async def toggle_peer_stories_hidden(self, /, chat_id: SupportsIndex, hidden: bool) -> bool:
        """
        Hide a chat's stories from the story list (into the hidden ones),
        or show them again.
        """
    async def toggle_stories_pinned(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex], pinned: bool) -> list[int]:
        """
        Keep stories on the profile after they expire (`pinned`), or stop
        keeping them; returns the ids that changed.
        """
    async def toggle_stories_pinned_to_top(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex]) -> bool:
        """
        Show these profile stories first (an empty list unpins them all).
        """
    async def unban_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex) -> None:
        """
        Unban a member (restore default permissions).
        """
    async def unpin_all_chat_messages(self, /, chat_id: SupportsIndex) -> None:
        """
        Unpin every message in a chat.
        """
    async def unpin_chat_message(self, /, chat_id: SupportsIndex, message_id: SupportsIndex = 0) -> None:
        """
        Unpin one message.
        """
    async def update_profile(self, /, first_name: str | None = None, last_name: str | None = None, bio: str | None = None) -> None:
        """
        Change the account's name and bio; `None` keeps a field.
        """
    async def update_story_album(self, /, chat_id: SupportsIndex, album_id: SupportsIndex, title: str | None = None, delete_story_ids: SupportsGetItem[int, SupportsIndex] | None = None, add_story_ids: SupportsGetItem[int, SupportsIndex] | None = None, order: SupportsGetItem[int, SupportsIndex] | None = None) -> str:
        """
        Rename a story album, remove and add stories, or set their order;
        what is left `None` stays. Returns the album as schema
        `story_album` JSON.
        """

def build_session(target: str, home_dc_id: SupportsIndex, auth_key: "bytes", self_json: str | None, peers_json: str) -> str:
    """
    Build an oxigram (grammers `SqliteSession`) from Pyrogram session data.

    Arguments:
    * `target`     – path of the session file to create (must not exist)
    * `home_dc_id` – Telegram datacenter the auth key belongs to
    * `auth_key`   – 256-byte permanent MTProto auth key
    * `self_json`  – `{"id", "is_bot", "access_hash"}` for the logged-in account
    * `peers_json` – JSON array of `{"id", "access_hash", "type"}` peers,
                      with `id` in Pyrogram's marked (Bot API) form and `type`
                      one of user/bot/group/supergroup/channel

    Returns a JSON summary.
    """

def parse_command(text: str, prefixes: SupportsGetItem[int, str], commands: SupportsGetItem[int, str], username: str, case_sensitive: bool) -> tuple[str, list[str]] | None:
    """
    Parse a command out of `text` as `filters.command` does, trying
    `prefixes` and `commands` in order. Returns `(command, args)`, with the
    command as registered rather than as typed, or `None` if nothing matches.
    """

def tl_schema() -> str:
    """
    The bundled TL schema (API and MTProto, layer `LAYER`) as JSON: every
    constructor with its id, namespace, parameters and category. The
    Python layer builds its `raw` types from it. Parsed once per process.
    """
