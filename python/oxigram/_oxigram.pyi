from _typeshed import SupportsGetItem
from typing import Any, Final, SupportsFloat, SupportsIndex, final

__all__ = ["CORE_VERSION", "LAYER", "SCHEMA_VERSION", "OxigramError", "PyClient", "parse_command", "srp_check_password", "srp_new_password", "srp_password_hash", "tl_schema"]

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
    def __new__(cls, /, api_id: SupportsIndex, api_hash: str, session_path: str | None, device_model: str | None = None, system_version: str | None = None, app_version: str | None = None, lang_code: str | None = None, ipv6: bool = False, sleep_threshold: SupportsIndex = 10, proxy_url: str | None = None, test_mode: bool = False, session_string: "tuple[int, int | None, bool, bytes, int, bool] | None" = None) -> PyClient:
        """
        Open the Pyrogram session file at `session_path` (or an in-memory
        session when it is `None`, filled from `session_string` if given),
        start the connection pool and connect to Telegram. The device and app fields are what `initConnection`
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
    async def activate_stealth_mode(self, /, past: bool = True, future: bool = True) -> Any | None:
        """
        Turn on stealth mode (Premium): erase the account's views of the
        last 5 minutes (`past`) and hide those of the next 25 (`future`).
        Returns the mode as schema `stealth_mode`.
        """
    async def add_chat_members(self, /, chat_id: SupportsIndex, user_ids: SupportsGetItem[int, SupportsIndex], forward_limit: SupportsIndex = 100) -> None:
        """
        Add users to a group or channel. Basic groups take one user per
        request and show new members up to `forward_limit` old messages.
        """
    async def add_contact(self, /, user_id: SupportsIndex, first_name: str, last_name: str = ..., phone_number: str = ..., share_phone_number: bool = False) -> Any:
        """
        Add a user to the account's contacts under a name. Returns the user
        as `user`.
        """
    async def add_sticker_to_set(self, /, user_id: SupportsIndex, name: str, sticker: Any, item: "dict[str, Any]") -> bool:
        """
        Add `sticker` (a local path, bytes, a URL or a file_id, uploaded to
        the chat with the set's owner `user_id`) with its `item` to the set
        `name` (`stickers.addStickerToSet`).
        """
    async def answer_callback_query(self, /, query_id: SupportsIndex, text: str | None = None, show_alert: bool = False, url: str | None = None, cache_time: SupportsIndex = 0) -> None:
        """
        Answer an inline callback button press.
        """
    async def answer_guest_query(self, /, guest_query_id: SupportsIndex, result: "dict[str, Any]") -> str:
        """
        Answer a guest query with an inline result descriptor (see
        `inline_results`), sending it in the chat the bot was summoned to
        (`messages.setBotGuestChatResult`); returns the sent message's
        inline message id.
        """
    async def answer_inline_query(self, /, query_id: SupportsIndex, results: "list[dict[str, Any]]", cache_time: SupportsIndex = 300, is_gallery: bool = False, is_personal: bool = False, next_offset: str | None = None, switch_pm_text: str | None = None, switch_pm_param: str | None = None, switch_webview_text: str | None = None, switch_webview_url: str | None = None) -> None:
        """
        Answer an inline query with result descriptors (see
        `inline_results`), their texts and entities already parsed by the
        Python layer. The button above the results opens a private chat with
        the bot (`switch_pm_text` and `switch_pm_param`) or, past Pyrogram
        2.0.106, a Web App (`switch_webview_text` and `switch_webview_url`).
        """
    async def answer_pre_checkout_query(self, /, query_id: SupportsIndex, ok: bool, error_message: str | None = None) -> bool:
        """
        Confirm (`ok`) or refuse a pre-checkout query; a refusal carries the
        error to show the user.
        """
    async def answer_shipping_query(self, /, query_id: SupportsIndex, ok: bool, shipping_options: "list[dict[str, Any]] | None" = None, error_message: str | None = None) -> bool:
        """
        Answer a shipping query: the options to ship with (`ok`), or the
        error to show the user.
        """
    async def answer_web_app_query(self, /, web_app_query_id: str, result: "dict[str, Any]") -> str | None:
        """
        Answer a web app query with an inline result descriptor (see
        `inline_results`); returns the sent message's inline message id, if
        any.
        """
    async def answer_widget_query(self, /, query_id: SupportsIndex, data: str | None = None) -> bool:
        """
        Answer a query from a widget (in a message, a shared widget or the
        bot's profile widget) with `data` for the widget
        (`messages.setBotWidgetQueryAnswer`).
        """
    async def append_todo_list(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, tasks: "list[dict[str, Any]]") -> bool:
        """
        Add tasks (the Bot API's `InputChecklistTask` fields, their entities
        already parsed) to a checklist (`messages.appendTodoList`).
        """
    async def apply_boost(self, /, chat_id: SupportsIndex, slots: SupportsGetItem[int, SupportsIndex] | None = None) -> Any:
        """
        Boost a chat from the account's boost `slots` (every free slot when
        none, `premium.applyBoost`); the account's boost slots afterwards,
        as a list of schema `my_boost`.
        """
    async def approve_suggested_post(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, send_date: SupportsIndex | None = None) -> None:
        """
        Approve a suggested post in a channel's direct messages chat, to be
        published at `send_date` (unix time), or at once without one.
        """
    async def ban_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, until_date: SupportsIndex | None = None) -> Any | None:
        """
        Ban (and kick) a member. `until_date` is a unix timestamp, if any.
        Returns the service message the kick produced as `message`, if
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
    async def change_sticker(self, /, sticker: str, emoji: str | None = None, keywords: str | None = None, mask_position: Any | None = None) -> bool:
        """
        Change a sticker of a set the bot made (`stickers.changeSticker`):
        its emoji, its comma-separated search `keywords` or its
        `mask_position`. Only what is given changes; an empty `keywords`
        removes them.
        """
    async def check_chat_invite(self, /, invite_hash: str) -> Any:
        """
        What an invite link's hash leads to: the chat's marked id when the
        account can see the chat (`{"chat_id"}`), else a preview
        (`{"preview": {"title", "type", "members_count", "photo",
        "members"}}`).
        """
    async def check_folder_invite_link(self, /, slug: str) -> Any:
        """
        What the folder link `slug` adds, as schema `folder_invite`
        (`chatlists.checkChatlistInvite`).
        """
    async def check_password(self, /, password: str) -> Any:
        """
        Answer the 2FA password challenge; returns the signed-in user.
        A wrong password raises `PASSWORD_HASH_INVALID`.
        """
    async def convert_gift_to_stars(self, /, business_connection_id: str | None, owned_gift_id: str) -> bool:
        """
        Convert a regular gift to Telegram Stars (`payments.convertStarGift`):
        a business account's through the connection, else the account's own.
        """
    async def create_channel(self, /, title: str, description: str, megagroup: bool) -> Any:
        """
        Create a broadcast channel, or with `megagroup` a supergroup.
        Returns it as `chat`.
        """
    async def create_chat_invite_link(self, /, chat_id: SupportsIndex, name: str | None = None, expire_date: SupportsIndex | None = None, member_limit: SupportsIndex | None = None, creates_join_request: bool = False, subscription_period: SupportsIndex | None = None, subscription_price: SupportsIndex | None = None) -> Any:
        """
        Create an additional invite link for a chat; with a
        `subscription_period` (seconds) and `subscription_price` (Telegram
        Stars), a subscription link. Returns it as `chat_invite_link`.
        """
    async def create_folder_invite_link(self, /, folder_id: SupportsIndex, chat_ids: SupportsGetItem[int, SupportsIndex], name: str = ...) -> Any:
        """
        A new shareable link of the folder `folder_id` that adds `chat_ids`,
        named `name`, as schema `folder_invite_link`
        (`chatlists.exportChatlistInvite`).
        """
    async def create_forum_topic(self, /, chat_id: SupportsIndex, name: str, icon_color: SupportsIndex | None = None, icon_custom_emoji_id: SupportsIndex | None = None) -> Any | None:
        """
        Create a topic in a forum; the reply's `forum_topic_created`
        service message as schema `message` (`None` if the reply
        carried none).
        """
    async def create_group(self, /, title: str, user_ids: SupportsGetItem[int, SupportsIndex]) -> Any:
        """
        Create a basic group with the given users. Returns it as `chat`.
        """
    async def create_invoice_link(self, /, invoice: "dict[str, Any]", business_connection_id: str | None = None) -> str:
        """
        Export a link to an invoice (`payments.exportInvoice`), through
        `business_connection_id` when given.
        """
    async def create_new_sticker_set(self, /, user_id: SupportsIndex, name: str, title: str, stickers: SupportsGetItem[int, Any], items: "list[dict[str, Any]]", sticker_type: str, needs_repainting: bool = False) -> bool:
        """
        Create a sticker set owned by `user_id` (`stickers.createStickerSet`)
        from `stickers` (each a local path, bytes, a URL or a file_id) and
        their `items` (format, emoji, mask position, keywords) in the same
        order. `sticker_type` is `regular`, `mask` or `custom_emoji`;
        `needs_repainting` makes custom emoji take the text's color.
        """
    async def create_story_album(self, /, chat_id: SupportsIndex, title: str, story_ids: SupportsGetItem[int, SupportsIndex]) -> Any:
        """
        Create a story album holding some of a chat's profile stories, as
        schema `story_album`.
        """
    async def decline_suggested_post(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, comment: str | None = None) -> None:
        """
        Decline a suggested post in a channel's direct messages chat,
        telling its author why with `comment`.
        """
    async def delete_bot_commands(self, /, scope: "dict[str, Any]", language_code: str = ...) -> bool:
        """
        Remove the bot's command list for a scope and language.
        """
    async def delete_business_account_gift(self, /, business_connection_id: str, owned_gift_id: str) -> bool:
        """
        Delete a business account's regular gift without getting Telegram
        Stars for it (`payments.deleteStarGift` through the connection).
        """
    async def delete_business_messages(self, /, business_connection_id: str, message_ids: SupportsGetItem[int, SupportsIndex]) -> bool:
        """
        Delete messages of one of a business account's chats on its behalf
        (`messages.deleteMessages` through the connection, for everyone).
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
    async def delete_contacts(self, /, user_ids: SupportsGetItem[int, SupportsIndex]) -> Any:
        """
        Remove users from the account's contacts. Returns the removed users
        as a list of `user` (empty when none was a contact).
        """
    async def delete_ephemeral_message(self, /, chat_id: SupportsIndex, receiver_user_id: SupportsIndex, ephemeral_message_id: SupportsIndex) -> bool:
        """
        Delete the ephemeral message `ephemeral_message_id` that
        `receiver_user_id` received in `chat_id` (`ephemeral.deleteMessage`).
        """
    async def delete_folder_invite_link(self, /, folder_id: SupportsIndex, slug: str) -> bool:
        """
        Delete the folder link `slug` of the folder `folder_id`
        (`chatlists.deleteExportedInvite`).
        """
    async def delete_forum_topic(self, /, chat_id: SupportsIndex, topic_id: SupportsIndex) -> None:
        """
        Delete a forum topic with all its messages. Telegram deletes a
        large topic in batches, so the request repeats until nothing is
        left.
        """
    async def delete_messages(self, /, chat_id: SupportsIndex, message_ids: SupportsGetItem[int, SupportsIndex], revoke: bool = True, business_connection_id: str | None = None) -> int:
        """
        Delete messages; returns the number actually deleted. `revoke`
        deletes them for everyone in private chats and basic groups;
        channel and supergroup deletions always are. `business_connection_id`
        deletes from a business account's chat.
        """
    async def delete_participant_reaction(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, participant_id: SupportsIndex) -> bool:
        """
        Remove the reaction `participant_id` (a user or a chat) put on a
        message (`messages.deleteParticipantReaction`).
        """
    async def delete_participant_reactions(self, /, chat_id: SupportsIndex, participant_id: SupportsIndex) -> bool:
        """
        Remove the recent reactions `participant_id` (a user or a chat) put
        on the messages of a chat (`messages.deleteParticipantReactions`).
        """
    async def delete_profile_photos(self, /, photo_ids: SupportsGetItem[int, str]) -> bool:
        """
        Delete the account's profile photos by their photo file ids.
        """
    async def delete_quick_reply(self, /, shortcut_id: SupportsIndex) -> bool:
        """
        Delete the quick reply `shortcut_id` with its messages
        (`messages.deleteQuickReplyShortcut`).
        """
    async def delete_saved_history(self, /, chat_id: SupportsIndex, min_date: SupportsIndex | None = None, max_date: SupportsIndex | None = None) -> bool:
        """
        Delete the Saved Messages that came from `chat_id`, only those sent
        from `min_date` and up to `max_date` when given
        (`messages.deleteSavedHistory`, repeated until done). True when
        anything was deleted.
        """
    async def delete_sticker_from_set(self, /, sticker: str) -> bool:
        """
        Remove the sticker `sticker` (a file_id) from its set
        (`stickers.removeStickerFromSet`).
        """
    async def delete_sticker_set(self, /, name: str) -> bool:
        """
        Delete the sticker set `name`, made by the bot
        (`stickers.deleteStickerSet`).
        """
    async def delete_stories(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex], business_connection_id: str | None = None) -> list[int]:
        """
        Delete stories; returns the ids that were deleted. With
        `business_connection_id`, a business account's stories, deleted
        through the connection (`chat_id` is then ignored).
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
    async def download_media(self, /, file_id: str, file_path: str | None = None, file_size: SupportsIndex | None = None) -> Any:
        """
        Download the media a file_id points at. With `file_path` the file is
        written there and the path returned; without it the bytes are
        returned (Pyrogram's `in_memory=True`). `file_size` is a hint: a file
        it says is over 10 MiB downloads several parts at a time.
        """
    async def edit_bot_access_settings(self, /, user_id: SupportsIndex, restricted: bool, added_user_ids: SupportsGetItem[int, SupportsIndex] | None = None) -> bool:
        """
        Let only the users `added_user_ids` (and the owner) use a bot the
        account manages, or with `restricted` false everyone
        (`bots.editAccessSettings`).
        """
    async def edit_chat_invite_link(self, /, chat_id: SupportsIndex, invite_link: str, name: str | None = None, expire_date: SupportsIndex | None = None, member_limit: SupportsIndex | None = None, creates_join_request: bool | None = None, revoked: bool = False) -> Any:
        """
        Edit an invite link of a chat, or with `revoked` revoke it. Returns
        the resulting link (the replacement, for a revoked primary link) as
        `chat_invite_link`.
        """
    async def edit_chat_participant_rank(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, rank: str) -> bool:
        """
        Set the tag (rank) of a regular member of a group or supergroup, or
        remove it with an empty `rank` (`messages.editChatParticipantRank`).
        """
    async def edit_ephemeral_message_caption(self, /, chat_id: SupportsIndex, receiver_user_id: SupportsIndex, ephemeral_message_id: SupportsIndex, caption: str, entities: "list[dict[str, Any]] | None" = None, invert_media: bool = False, reply_markup: "dict[str, Any] | None" = None) -> bool:
        """
        Edit the caption of the ephemeral message `ephemeral_message_id`
        that `receiver_user_id` received in `chat_id`; `invert_media` shows
        it above the media. Returns `True`.
        """
    async def edit_ephemeral_message_media(self, /, chat_id: SupportsIndex, receiver_user_id: SupportsIndex, ephemeral_message_id: SupportsIndex, media: Any, media_meta: "dict[str, Any]", thumb: Any | None = None, caption: str | None = None, entities: "list[dict[str, Any]] | None" = None, reply_markup: "dict[str, Any] | None" = None, cover: Any | None = None, live_video: Any | None = None) -> bool:
        """
        Replace the media of the ephemeral message `ephemeral_message_id`
        that `receiver_user_id` received in `chat_id`, with the media and
        descriptor `edit_message_media` takes; a `caption` of `None` keeps
        the message's caption. Returns `True`.
        """
    async def edit_ephemeral_message_reply_markup(self, /, chat_id: SupportsIndex, receiver_user_id: SupportsIndex, ephemeral_message_id: SupportsIndex, reply_markup: "dict[str, Any] | None" = None) -> bool:
        """
        Replace the inline keyboard of the ephemeral message
        `ephemeral_message_id` that `receiver_user_id` received in `chat_id`;
        `None` removes it. Returns `True`.
        """
    async def edit_ephemeral_message_text(self, /, chat_id: SupportsIndex, receiver_user_id: SupportsIndex, ephemeral_message_id: SupportsIndex, text: str, entities: "list[dict[str, Any]] | None" = None, reply_markup: "dict[str, Any] | None" = None, rich_message: "dict[str, Any] | None" = None, rich_media: SupportsGetItem[int, tuple[Any, Any | None, Any]] | None = None) -> bool:
        """
        Edit the text of the ephemeral message `ephemeral_message_id` that
        `receiver_user_id` received in `chat_id` (`ephemeral.editMessage`),
        with the entities the Python layer parsed, or `rich_message` (with
        the `media` it names, as in `send_rich_message`) in its place.
        Returns `True`.
        """
    async def edit_folder_invite_link(self, /, folder_id: SupportsIndex, slug: str, chat_ids: SupportsGetItem[int, SupportsIndex] | None = None, name: str | None = None) -> Any:
        """
        Rename the folder link `slug` of the folder `folder_id` or change
        the chats it adds (only what is given changes), as schema
        `folder_invite_link` (`chatlists.editExportedInvite`).
        """
    async def edit_forum_topic(self, /, chat_id: SupportsIndex, topic_id: SupportsIndex, name: str | None = None, icon_custom_emoji_id: SupportsIndex | None = None, closed: bool | None = None, hidden: bool | None = None) -> None:
        """
        Rename, re-icon, close, reopen, hide or unhide a forum topic; the
        fields left `None` stay as they are.
        """
    async def edit_inline_message(self, /, inline_message_id: str, text: str | None = None, entities: "list[dict[str, Any]] | None" = None, link_preview: bool = True, media: Any | None = None, media_meta: "dict[str, Any] | None" = None, thumb: Any | None = None, reply_markup: "dict[str, Any] | None" = None, invert_media: bool = False, web_page: "dict[str, Any] | None" = None, rich_message: "dict[str, Any] | None" = None, rich_media: SupportsGetItem[int, tuple[Any, Any | None, Any]] | None = None, cover: Any | None = None, live_video: Any | None = None) -> bool:
        """
        Edit a message sent through inline mode, on the DC its id names:
        its text (or caption) with `entities`, its media (as in
        `edit_message_media`), and its inline keyboard; `invert_media` shows
        a caption above the media (or the link preview above the text), and
        `web_page` picks a text's link preview (see [`web_page_media`]).
        `rich_message` (with the `media` it names, as in
        `send_rich_message`) replaces the text with a rich message. A new
        video's `cover` (a photo, in any of the media input forms) goes on
        it, and a live photo's video (`live_video`, `kind` `live_photo`) on
        the new photo, as in `edit_message_media`.
        Returns whether Telegram applied the edit.
        """
    async def edit_inline_widget_data(self, /, inline_message_id: str, public_data: str | None = None, chat_data: str | None = None) -> bool:
        """
        Replace the public data and/or the per-message data of the widget in
        a message sent through inline mode, on the DC its id names
        (`messages.editInlineBotMessageWidgetData`); `None` keeps one, an
        empty string removes it.
        """
    async def edit_message_checklist(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, checklist: "dict[str, Any]", reply_markup: "dict[str, Any] | None" = None, business_connection_id: str | None = None) -> Any:
        """
        Replace the checklist of a checklist message (`messages.editMessage`
        with `inputMediaTodo`); returns the edited message.
        `business_connection_id` edits a business account's message.
        """
    async def edit_message_live_location(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, latitude: SupportsFloat | SupportsIndex, longitude: SupportsFloat | SupportsIndex, horizontal_accuracy: SupportsFloat | SupportsIndex | None = None, live_period: SupportsIndex | None = None, heading: SupportsIndex | None = None, proximity_alert_radius: SupportsIndex | None = None, reply_markup: "dict[str, Any] | None" = None, business_connection_id: str | None = None) -> Any:
        """
        Move a live location to a new point, `horizontal_accuracy` meters
        around it; `live_period`, `heading` and `proximity_alert_radius`
        change those, when given. `business_connection_id` edits a business
        account's message. Returns the edited message.
        """
    async def edit_message_media(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, media: Any, media_meta: "dict[str, Any]", thumb: Any | None = None, caption: str | None = None, entities: "list[dict[str, Any]] | None" = None, reply_markup: "dict[str, Any] | None" = None, business_connection_id: str | None = None, cover: Any | None = None, live_video: Any | None = None) -> Any:
        """
        Replace a message's media; returns the edited message.

        `media` is a local path, raw bytes, an HTTP(S) URL or a `file_id`;
        `media_meta` is the `InputMedia*` descriptor (kind, dimensions,
        duration, `has_spoiler`, `show_caption_above_media`, performer/title,
        `file_name`). A `caption`
        of `None` keeps the original caption; `""` clears it.
        `business_connection_id` edits a business account's message. A
        video's `cover` (a photo, in any of the media input forms) and its
        `start_timestamp` (in `media_meta`) go on the new video, and a live
        photo's video (`live_video`, `kind` `live_photo`) on the new photo.
        """
    async def edit_message_reply_markup(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, reply_markup: "dict[str, Any] | None" = None, business_connection_id: str | None = None) -> Any:
        """
        Edit only the reply markup of a message; returns the edited message.
        `business_connection_id` edits a business account's message.
        """
    async def edit_message_text(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, text: str, link_preview: bool = True, reply_markup: "dict[str, Any] | None" = None, entities: "list[dict[str, Any]] | None" = None, invert_media: bool = False, web_page: "dict[str, Any] | None" = None, business_connection_id: str | None = None, rich_message: "dict[str, Any] | None" = None, rich_media: SupportsGetItem[int, tuple[Any, Any | None, Any]] | None = None) -> Any:
        """
        Edit the text (or caption) of an existing message; `invert_media`
        shows a caption above the media (or the link preview above the
        text), and `web_page` picks the link preview (see
        [`web_page_media`]). Returns the edited message.
        `business_connection_id` edits a business account's message through
        its bot's connection. `rich_message` (with the `media` it names, as
        in `send_rich_message`) replaces the text with a rich message.
        """
    async def edit_message_widget_data(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, public_data: str | None = None, chat_data: str | None = None) -> bool:
        """
        Replace the public data and/or the per-message data of the widget in
        a message (`messages.editMessageWidgetData`); `None` keeps one, an
        empty string removes it.
        """
    async def edit_profile_widget_chat_data(self, /, user_id: SupportsIndex, chat_data: str) -> bool:
        """
        Replace the data the bot's own profile widget shows one user
        (`bots.editProfileWidgetChatData`).
        """
    async def edit_profile_widget_data(self, /, public_data: str, cache_time: SupportsIndex | None = None) -> bool:
        """
        Replace the public data of the bot's own profile widget, cached by
        clients for `cache_time` seconds (`bots.editProfileWidgetData`).
        """
    async def edit_star_subscription(self, /, subscription_id: str, is_canceled: bool) -> bool:
        """
        Cancel the account's Telegram Stars subscription `subscription_id`
        (`is_canceled`), or renew a canceled one before it ends
        (`payments.changeStarsSubscription`).
        """
    async def edit_story(self, /, chat_id: SupportsIndex, story_id: SupportsIndex, media: Any | None = None, thumb: Any | None = None, meta: "dict[str, Any] | None" = None, caption: str | None = None, entities: "list[dict[str, Any]] | None" = None, privacy: "dict[str, Any] | None" = None, areas: "list[dict[str, Any]] | None" = None, music_file_id: str | None = None) -> Any | None:
        """
        Edit a story: its media (`(media, thumb, meta)` as in
        `send_story`), its caption (`caption` with `entities`; an
        empty one removes it) or who may see it (`privacy`). What is
        left `None` stays; `areas` replaces the clickable areas and
        `music_file_id` the audio. Returns the story as schema `story`.
        """
    async def edit_user_star_subscription(self, /, user_id: SupportsIndex, telegram_payment_charge_id: str, is_canceled: bool) -> bool:
        """
        Cancel a user's subscription paid in Telegram Stars, or with
        `is_canceled` false take the cancellation back
        (`payments.botCancelStarsSubscription`).
        """
    async def edit_widget_data(self, /, widget_id: SupportsIndex, public_data: str, cache_time: SupportsIndex | None = None) -> bool:
        """
        Replace the public data of a shared widget the bot created, cached
        by clients for `cache_time` seconds (`messages.editWidgetData`).
        """
    async def export_bot_token(self, /, user_id: SupportsIndex, revoke: bool) -> str:
        """
        The token of a bot the account manages (`bots.exportBotToken`); with
        `revoke`, the current token stops working and a new one is made.
        """
    async def export_chat_invite_link(self, /, chat_id: SupportsIndex) -> str:
        """
        Replace a chat's primary invite link with a new one, revoking the
        old; returns the new link.
        """
    def export_session(self, /) -> tuple[int, int | None, bool, bytes, int, bool] | None:
        """
        The session's `sessions` row, for `export_session_string`: DC id,
        API id, test-mode flag, auth key, user id and bot flag, or `None`
        before an account signs in.
        """
    async def export_story_link(self, /, chat_id: SupportsIndex, story_id: SupportsIndex) -> str:
        """
        The t.me link of a public story.
        """
    async def forward_messages(self, /, chat_id: SupportsIndex, from_chat_id: SupportsIndex, message_ids: SupportsGetItem[int, SupportsIndex], disable_notification: bool = False, schedule_date: SupportsIndex | None = None, protect_content: bool = False, message_thread_id: SupportsIndex | None = None, send_options: "dict[str, Any] | None" = None, video_start_timestamp: SupportsIndex | None = None, drop_author: bool = False, drop_media_captions: bool = False) -> Any:
        """
        Forward messages from one chat to another. Returns the forwarded
        messages as a list of `message`; `message_thread_id` posts
        them in a forum topic. `send_options` carries the send options
        Pyrogram's forwards lacked (paid sends, a direct messages topic, a
        suggested post, an effect); the delivery flags stay the arguments
        before it. `video_start_timestamp` changes where a forwarded video
        starts playing. `drop_author` sends copies, without the forward
        header (`Client.copy_messages`), and `drop_media_captions` copies
        media without their captions.
        """
    async def get_album_stories_page(self, /, chat_id: SupportsIndex, album_id: SupportsIndex, offset: SupportsIndex = 0, limit: SupportsIndex = 100) -> Any:
        """
        One page of the stories in an album, in the album's order, as
        `{"count", "stories"}`; the next page starts at `offset` (a
        position in the album).
        """
    async def get_all_stories_page(self, /, hidden: bool = False, next: bool = False, state: str | None = None) -> Any:
        """
        One page of the stories of every chat the account follows (with
        `hidden`, of the chats whose stories it hid), as `{"state",
        "has_more", "count", "chats", "stealth_mode"}`. The next page
        passes `next` with the previous `state`.
        """
    async def get_available_gifts(self, /) -> Any:
        """
        The regular gifts that can be sent now (`payments.getStarGifts`), as
        schema `gifts`.
        """
    async def get_available_reactions(self, /) -> Any:
        """
        Every emoji reaction Telegram offers, as a list of
        `{"emoji", "title", "is_premium", "is_active"}`.
        """
    async def get_birthdays(self, /) -> Any:
        """
        The contacts with a birthday today or in the next days, as a list of
        schema `close_birthday_user` (`contacts.getBirthdays`).
        """
    async def get_boosts(self, /, chat_id: SupportsIndex, offset: str, limit: SupportsIndex, gifts: bool = False) -> Any:
        """
        A page of up to `limit` of a chat's boosts from `offset` (empty for
        the first page), only the ones from gift codes with `gifts`, as
        schema `boosts_page` (`premium.getBoostsList`).
        """
    async def get_boosts_status(self, /, chat_id: SupportsIndex) -> Any:
        """
        A chat's boost level and progress, as schema `chat_boost_status`
        (`premium.getBoostsStatus`).
        """
    async def get_bot_access_settings(self, /, user_id: SupportsIndex) -> Any:
        """
        Who may use a bot the account manages (`bots.getAccessSettings`), as
        schema `{is_access_restricted, added_users}`.
        """
    async def get_bot_commands(self, /, scope: "dict[str, Any]", language_code: str = ...) -> Any:
        """
        The bot's command list for a scope and language, as a list of
        `{"command", "description", "is_ephemeral"}`.
        """
    async def get_bot_default_privileges(self, /, for_channels: bool = False) -> Any | None:
        """
        The admin rights the bot suggests for groups (or channels), as
        `privileges`, or `None` when none are set.
        """
    async def get_bot_info(self, /, language_code: str) -> Any:
        """
        The bot's own name, short description (`about`) and description for
        the users of `language_code` (`bots.getBotInfo`), as schema
        `{name, about, description}`.
        """
    async def get_business_connection(self, /, business_connection_id: str) -> Any:
        """
        The bot's connection to a business account, as schema
        `business_connection`.
        """
    async def get_chat(self, /, chat_id: SupportsIndex) -> Any:
        """
        Full chat information as schema `chat`: the `peer_json` fields plus
        `dc_id`, `bio` (users), `description`, `members_count`,
        `invite_link`, `has_protected_content`, `sticker_set_name`,
        `can_set_sticker_set`, `linked_chat` (groups/channels) and
        `pinned_message_id` (the Python layer fetches that message), and the
        Bot API's `ChatFullInfo` fields past Pyrogram 2.0.106
        (`src/convert/full_chat.rs`).
        """
    async def get_chat_admin_invite_links(self, /, chat_id: SupportsIndex, admin_id: SupportsIndex, revoked: bool = False, limit: SupportsIndex = 100, offset_date: SupportsIndex | None = None, offset_link: str | None = None) -> Any:
        """
        One page of the invite links an admin made in a chat, as
        `{"count", "invite_links"}`. The next page starts after the
        previous page's last link (its date and URL).
        """
    async def get_chat_admins_with_invite_links(self, /, chat_id: SupportsIndex) -> Any:
        """
        The admins of a chat who made invite links, with their link counts,
        as a list of `chat_admin_with_invite_links`.
        """
    async def get_chat_event_log(self, /, chat_id: SupportsIndex, query: str = ..., offset_id: SupportsIndex = 0, limit: SupportsIndex = 100, filter: "dict[str, bool] | None" = None, user_ids: SupportsGetItem[int, SupportsIndex] | None = None) -> Any:
        """
        One page of a supergroup's or channel's admin log as a list of
        `chat_event`, newest first, below event `offset_id` (0: from the
        newest). `filter` is a `ChatEventFilter`'s event kinds, and
        `user_ids` the admins whose actions to list.
        """
    async def get_chat_history(self, /, chat_id: SupportsIndex, limit: SupportsIndex = 100, offset: SupportsIndex = 0, offset_id: SupportsIndex = 0, offset_date: SupportsIndex = 0) -> Any:
        """
        One page of a chat's history as a list of `message`, newest
        first; the Python layer does the paging. `offset` is the wire's
        `add_offset`, `offset_date` a unix timestamp.
        """
    async def get_chat_history_count(self, /, chat_id: SupportsIndex) -> int:
        """
        The number of messages in a chat, read off a one-message
        `messages.getHistory` page. A `messages.messages` reply has no count
        field, so its page length is used (as Pyrogram does).
        """
    async def get_chat_invite_importers(self, /, chat_id: SupportsIndex, invite_link: str | None = None, requested: bool = False, query: str | None = None, limit: SupportsIndex = 100, offset_date: SupportsIndex = 0, offset_user: SupportsIndex | None = None) -> Any:
        """
        One page of the users who joined a chat (by `invite_link`, or by any
        link), or with `requested` who asked to join, as
        `{"count", "joiners"}`. The next page starts after the previous
        page's last joiner (their join date and user id).
        """
    async def get_chat_invite_link(self, /, chat_id: SupportsIndex, invite_link: str) -> Any:
        """
        One invite link of a chat as `chat_invite_link`.
        """
    async def get_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex) -> Any:
        """
        One chat member as `chat_member` (status, user, privileges).
        """
    async def get_chat_members(self, /, chat_id: SupportsIndex, query: str = ..., filter: str = ..., offset: SupportsIndex = 0, limit: SupportsIndex = 200) -> Any:
        """
        One page of chat members as `{total, members}`. `filter` is a
        `ChatMembersFilter` value; `query` narrows the search, banned and
        restricted filters. Basic groups have no server-side filtering:
        they list every member, paged here.
        """
    async def get_chat_members_count(self, /, chat_id: SupportsIndex) -> int:
        """
        Number of members in a chat.
        """
    async def get_chat_menu_button(self, /, chat_id: SupportsIndex | None = None) -> Any:
        """
        The bot's menu button in one private chat, or (no `chat_id`) the
        default, as `{"type", "text"?, "url"?}`.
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
    async def get_chats_to_send_stories(self, /) -> Any:
        """
        The channels the account may post stories in, as a list of
        `chat`.
        """
    async def get_common_chats(self, /, user_id: SupportsIndex) -> Any:
        """
        The groups and channels the account shares with a user, as a
        array of `chat`; anything but a user raises `ValueError`.
        """
    async def get_connected_bots(self, /) -> Any:
        """
        The bots connected to the business account as a list of schema
        `business_connected_bot` (`account.getConnectedBots`).
        """
    async def get_contacts(self, /) -> Any:
        """
        The account's contacts as a list of `user`.
        """
    async def get_custom_emoji_stickers(self, /, custom_emoji_ids: SupportsGetItem[int, SupportsIndex]) -> Any:
        """
        The stickers behind custom emoji ids, as a list of `sticker`.
        """
    async def get_default_emoji_statuses(self, /) -> Any:
        """
        Telegram's suggested emoji statuses, as a list of
        `{"custom_emoji_id", "until_date"}`.
        """
    async def get_dialogs(self, /, offset_date: SupportsIndex = 0, offset_id: SupportsIndex = 0, offset_peer_id: SupportsIndex | None = None, limit: SupportsIndex = 100) -> Any:
        """
        One page of the dialog list as a list of `dialog`, newest
        first; the Python layer does the paging. `offset_peer_id` is the
        marked id of the peer the page starts at (`None`: the beginning).
        """
    async def get_dialogs_count(self, /, pinned_only: bool = False) -> int:
        """
        The number of dialogs (only pinned ones with `pinned_only`). A
        `messages.dialogs` reply has no count field, so its page length is
        used (as Pyrogram does).
        """
    async def get_discussion_message(self, /, chat_id: SupportsIndex, message_id: SupportsIndex) -> Any:
        """
        The discussion-group copy of a channel post (where its comments
        thread starts), as `message`.
        """
    async def get_discussion_replies(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, offset: SupportsIndex = 0, limit: SupportsIndex = 100) -> Any:
        """
        One page of the replies to a message (a channel post's comments) as
        `{"count", "messages"}`, newest first, skipping `offset`.
        """
    async def get_fact_checks(self, /, chat_id: SupportsIndex, message_ids: SupportsGetItem[int, SupportsIndex]) -> Any:
        """
        The fact checks of messages `message_ids`, as a list of schema
        `fact_check` (`null` for a message without one) in the same order
        (`messages.getFactCheck`).
        """
    async def get_folder_invite_links(self, /, folder_id: SupportsIndex) -> Any:
        """
        The shareable links of the folder `folder_id`, as a list of schema
        `folder_invite_link` (`chatlists.getExportedInvites`).
        """
    async def get_folders(self, /) -> Any:
        """
        The account's folders as schema `folders` (`messages.getDialogFilters`),
        their chats looked up with `messages.getPeerDialogs`.
        """
    async def get_forum_topic_icon_stickers(self, /) -> Any:
        """
        The custom emoji any user may set as a forum topic's icon, as schema
        `sticker_set` (the default topic icons set).
        """
    async def get_forum_topics(self, /, chat_id: SupportsIndex, query: str | None = None, limit: SupportsIndex = 100, offset_date: SupportsIndex = 0, offset_id: SupportsIndex = 0, offset_topic: SupportsIndex = 0) -> Any:
        """
        One page of a forum's topics, most recently active first, as
        `{"count", "topics"}` (`topics` of schema `forum_topic`). The
        next page starts after the previous page's last topic: its top
        message's date and id, and its own id.
        """
    async def get_forum_topics_by_id(self, /, chat_id: SupportsIndex, topic_ids: SupportsGetItem[int, SupportsIndex]) -> Any:
        """
        Some of a forum's topics by id, as `{"count", "topics"}`
        (`topics` of schema `forum_topic`, a deleted one with only its id).
        """
    async def get_game_high_scores(self, /, user_id: SupportsIndex, chat_id: SupportsIndex, message_id: SupportsIndex) -> Any:
        """
        The high scores around a user's in the game of a message, as a
        array of `{"user", "score", "position"}`.
        """
    async def get_giveaway_info(self, /, chat_id: SupportsIndex, message_id: SupportsIndex) -> Any:
        """
        What the account knows of the giveaway in message `message_id`, as
        schema `giveaway_info` (`payments.getGiveawayInfo`).
        """
    async def get_global_privacy_settings(self, /) -> Any:
        """
        The account's global privacy settings as schema
        `global_privacy_settings` (`account.getGlobalPrivacySettings`).
        """
    async def get_me(self, /) -> Any:
        """
        Schema `user` for the logged-in account.
        """
    async def get_message_reactors(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, reaction: "dict[str, Any] | None" = None, offset: str | None = None, limit: SupportsIndex = 100) -> Any:
        """
        A page of up to `limit` of who reacted to a message, only with
        `reaction` when given, from `offset` (none for the first page), as
        `{"count", "reactors", "next_offset"}` (`messages.getMessageReactionsList`).
        """
    async def get_message_read_date(self, /, chat_id: SupportsIndex, message_id: SupportsIndex) -> int:
        """
        When the other side of a private chat read the account's message
        `message_id`, as a unix time (`messages.getOutboxReadDate`).
        """
    async def get_messages(self, /, chat_id: SupportsIndex, message_ids: SupportsGetItem[int, SupportsIndex] | None = None, reply_to_message_ids: SupportsGetItem[int, SupportsIndex] | None = None) -> Any:
        """
        Fetch messages as a list of `message`: those in `message_ids`,
        or else the messages that `reply_to_message_ids` reply to.
        """
    async def get_my_boosts(self, /) -> Any:
        """
        The account's boost slots, as a list of schema `my_boost`
        (`premium.getMyBoosts`).
        """
    async def get_my_star_balance(self, /, business_connection_id: str | None = None) -> Any:
        """
        The account's balance in Telegram Stars (`payments.getStarsStatus`),
        as schema `star_amount`; with `business_connection_id`, the business
        account's, read through the connection.
        """
    async def get_nearby_chats(self, /, latitude: SupportsFloat | SupportsIndex, longitude: SupportsFloat | SupportsIndex) -> Any:
        """
        The groups near a location, as a list of `chat` objects with
        their `distance` in meters.
        """
    async def get_owned_gifts(self, /, chat_id: SupportsIndex | None, filters: "dict[str, Any]", offset: str, limit: SupportsIndex, business_connection_id: str | None = None, with_ids: bool = False) -> Any:
        """
        A page of the gifts a user or chat owns (`payments.getSavedStarGifts`),
        as schema `owned_gifts`; `filters` has the Bot API's `exclude_*` and
        `sort_by_price` flags. With `business_connection_id` the page is the
        business account's, read through the connection, and its gifts carry
        their `owned_gift_id` (`chat_id` is then ignored); so do they with
        `with_ids` (a user account's own gifts, or a chat's it manages).
        """
    async def get_password_hint(self, /) -> str | None:
        """
        The hint of the pending 2FA password, if any.
        """
    async def get_peer_stories(self, /, chat_id: SupportsIndex) -> Any:
        """
        The stories a chat has up right now, as `{"max_read_id",
        "stories"}` (`stories` of schema `story`).
        """
    async def get_personal_channel_history(self, /, user_id: SupportsIndex, limit: SupportsIndex) -> Any:
        """
        The last `limit` messages of the personal channel a user shows on
        their profile (`messages.getPersonalChannelHistory`), newest first,
        as a list of `message`.
        """
    async def get_privacy(self, /, key: str) -> Any:
        """
        The rules of the privacy setting `key` (a `PrivacyKey` value) as a
        list of schema `privacy_rule` (`account.getPrivacy`).
        """
    async def get_quick_replies(self, /) -> Any:
        """
        The account's quick replies as a list of schema
        `quick_reply_shortcut` (`messages.getQuickReplies`).
        """
    async def get_quick_reply_messages(self, /, shortcut_id: SupportsIndex, message_ids: SupportsGetItem[int, SupportsIndex] | None = None) -> Any:
        """
        The messages of the quick reply `shortcut_id` (only `message_ids`
        when given) as a list of schema `message`
        (`messages.getQuickReplyMessages`).
        """
    async def get_resale_gifts(self, /, gift_id: SupportsIndex, offset: str = ..., limit: SupportsIndex = 100, sort_by_price: bool = False, sort_by_number: bool = False) -> Any:
        """
        A page of the unique gifts upgraded from the regular gift `gift_id`
        that are for sale, as schema `gifts_for_resale`
        (`payments.getResaleStarGifts`); newest listings first unless sorted
        by price or by number.
        """
    async def get_saved_dialogs(self, /, offset_date: SupportsIndex = 0, offset_id: SupportsIndex = 0, offset_peer_id: SupportsIndex | None = None, limit: SupportsIndex = 100, exclude_pinned: bool = False) -> Any:
        """
        One page of the chats Saved Messages came from as a list of schema
        `saved_dialog`, newest first (`messages.getSavedDialogs`); the
        Python layer does the paging. `offset_peer_id` is the marked id of
        the chat the page starts at (`None`: the beginning).
        """
    async def get_saved_history(self, /, chat_id: SupportsIndex, limit: SupportsIndex = 100, offset_id: SupportsIndex = 0, offset_date: SupportsIndex = 0) -> Any:
        """
        One page of the Saved Messages that came from `chat_id` as a list
        of schema `message`, newest first (`messages.getSavedHistory`); the
        Python layer does the paging.
        """
    async def get_saved_reaction_tags(self, /, chat_id: SupportsIndex | None = None) -> Any:
        """
        The reaction tags of the account's Saved Messages, or of the ones
        from `chat_id`, as a list of schema `saved_reaction_tag`
        (`messages.getSavedReactionTags`).
        """
    async def get_send_as_chats(self, /, chat_id: SupportsIndex) -> Any:
        """
        The identities the account can send as in a chat, as a list of
        `chat` objects.
        """
    async def get_share_theme_backdrops(self, /) -> Any:
        """
        The backdrops a share theme may use as its background
        (`messages.getShareThemeBackdrops`), as schema
        `{backdrops: [{id, name, colors}]}`.
        """
    async def get_similar_channels(self, /, chat_id: SupportsIndex | None = None) -> Any:
        """
        Channels like `chat_id`, or like the channels the account joined
        when none (`channels.getChannelRecommendations`), as a list of
        schema chats.
        """
    async def get_star_subscriptions(self, /, offset: str = ..., expiring_only: bool = False) -> Any:
        """
        A page of the account's Telegram Stars subscriptions, from `offset`,
        as schema `star_subscriptions`; `expiring_only` keeps those the
        balance can't renew (`payments.getStarsSubscriptions`).
        """
    async def get_star_transactions(self, /, offset: str, limit: SupportsIndex) -> Any:
        """
        A page of the account's Telegram Stars transactions, newest first
        (`payments.getStarsTransactions`), as schema `star_transactions`:
        `offset` is the previous page's `next_offset` (empty for the first).
        """
    async def get_sticker_set(self, /, name: str) -> Any:
        """
        The sticker set with the short `name` (`messages.getStickerSet`), as
        schema `sticker_set`.
        """
    async def get_sticker_set_name(self, /, set_id: SupportsIndex, access_hash: SupportsIndex) -> str:
        """
        The short name of the sticker set `(set_id, access_hash)` names.
        """
    async def get_stories_by_id(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex]) -> Any:
        """
        Stories of a chat by id, as `{"count", "stories"}` (`stories`
        of schema `story`; a deleted one keeps only its id).
        """
    async def get_stories_max_ids(self, /, chat_ids: SupportsGetItem[int, SupportsIndex]) -> list[int | None]:
        """
        The id of the latest story of each chat (`None` for none), in the
        order asked.
        """
    async def get_stories_page(self, /, chat_id: SupportsIndex, archive: bool = False, offset_id: SupportsIndex = 0, limit: SupportsIndex = 100) -> Any:
        """
        One page of a chat's stories kept on its profile, or with `archive`
        of every story it posted (own chats only), newest first, as
        `{"count", "stories"}`. The next page starts before
        `offset_id`.
        """
    async def get_stories_views(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex]) -> Any:
        """
        The current view counts of some stories, as a list of schema
        `story_views` in the order asked.
        """
    async def get_story_albums(self, /, chat_id: SupportsIndex) -> Any:
        """
        A chat's story albums, as a list of schema `story_album`.
        """
    async def get_story_reactions_page(self, /, chat_id: SupportsIndex, story_id: SupportsIndex, reaction: "dict[str, Any] | None" = None, forwards_first: bool = False, offset: str | None = None, limit: SupportsIndex = 100) -> Any:
        """
        One page of who reacted to a story (one reaction only, with
        `reaction`), as `{"count", "interactions", "next_offset"}`;
        the next page starts at `next_offset`.
        """
    async def get_story_views_page(self, /, chat_id: SupportsIndex, story_id: SupportsIndex, query: str | None = None, only_contacts: bool = False, reactions_first: bool = False, forwards_first: bool = False, offset: str = ..., limit: SupportsIndex = 100) -> Any:
        """
        One page of who saw one of the account's stories (and who forwarded
        or reposted it), as `{"count", "views_count", "forwards_count",
        "reactions_count", "interactions", "next_offset"}`. `query`
        filters by name; the next page starts at `next_offset`.
        """
    async def get_unique_gift(self, /, name: str) -> Any:
        """
        A unique gift by its name (`payments.getUniqueStarGift`), as schema
        `unique_gift`.
        """
    async def get_user_chat_boosts(self, /, chat_id: SupportsIndex, user_id: SupportsIndex) -> Any:
        """
        The boosts a user gave a chat, as schema `user_chat_boosts`.
        """
    async def get_user_photos(self, /, user_id: SupportsIndex, offset: SupportsIndex = 0, limit: SupportsIndex = 100) -> Any:
        """
        One page of a user's profile photos as `{"count", "photos"}`,
        newest first, skipping `offset`.
        """
    async def get_user_profile_audios(self, /, user_id: SupportsIndex, offset: SupportsIndex = 0, limit: SupportsIndex = 100) -> Any:
        """
        One page of the audios on a user's profile (`users.getSavedMusic`)
        as `{"total_count", "audios"}`, skipping `offset`.
        """
    async def get_users(self, /, user_ids: SupportsGetItem[int, SupportsIndex]) -> Any:
        """
        Fetch one or more users by marked id; returns a list of `user`.
        """
    async def gift_premium_subscription(self, /, user_id: SupportsIndex, month_count: SupportsIndex, star_count: SupportsIndex, text: str | None = None, entities: "list[dict[str, Any]] | None" = None) -> None:
        """
        Gift a user Telegram Premium for `month_count` months, paid with
        `star_count` Telegram Stars (`inputInvoicePremiumGiftStars` through
        `payments.getPaymentForm` and `payments.sendStarsForm`); a price above
        `star_count` is refused. `text` with `entities` goes along with it.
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
    async def ingest_raw_peers(self, /, users: SupportsGetItem[int, SupportsGetItem[int, SupportsIndex]], chats: SupportsGetItem[int, SupportsGetItem[int, SupportsIndex]]) -> None:
        """
        Cache the users and chats of a raw `invoke` reply (each a boxed TL
        `User` or `Chat`, as `pyrogram.raw` writes it), as Pyrogram does
        with every raw reply, so the peers resolve afterwards. Objects the
        bundled schema cannot read are skipped.
        """
    async def invite_users_to_bot(self, /, bot_id: SupportsIndex, user_ids: SupportsGetItem[int, SupportsIndex]) -> bool:
        """
        Invite `user_ids` to the private chat with `bot_id`, a bot the
        account owns (`messages.inviteUsersToBot`); the bot may then write
        to them.
        """
    async def is_authorized(self, /) -> bool:
        """
        True if the session has a signed-in account, as its `sessions` row
        records (what Pyrogram's `connect` returns; no request is made).
        """
    async def join_chat(self, /, chat_id: SupportsIndex | None = None, invite_hash: str | None = None) -> Any:
        """
        Join a public supergroup or channel by id, or any chat by the hash of
        an invite link. Returns the chat as `chat`.
        """
    async def join_folder(self, /, slug: str, chat_ids: SupportsGetItem[int, SupportsIndex]) -> None:
        """
        Add the folder of the link `slug` with the chats `chat_ids`, joining
        them (`chatlists.joinChatlistInvite`).
        """
    async def leave_chat(self, /, chat_id: SupportsIndex, delete: bool = False) -> None:
        """
        Leave a group or channel; for a basic group `delete` also clears the
        dialog's history. A user raises `ValueError`.
        """
    async def leave_folder(self, /, folder_id: SupportsIndex, chat_ids: SupportsGetItem[int, SupportsIndex]) -> None:
        """
        Remove the folder `folder_id`, added from a link, and leave the
        chats `chat_ids` (`chatlists.leaveChatlist`).
        """
    async def mark_chat_unread(self, /, chat_id: SupportsIndex) -> bool:
        """
        Mark a dialog as unread.
        """
    async def next_updates(self, /, with_raw: bool = True) -> list[Any] | None:
        """
        Wait for updates and return the envelopes of all that are ready (at
        least one), oldest first, as dicts (built directly, not via JSON; the
        null fields of a message and of its peers are left out), or
        `None` once `stop()` has been called and the updates read before it
        have been returned.

        With `with_raw`, an envelope also carries its update as raw TL for
        raw handlers: `raw` (the serialized update) and `users`/`chats` (the
        serialized peers it arrived with). Without it those keys are absent
        and nothing is re-serialized. Updates are read ahead, so a change
        applies to the ones read after it.
        """
    async def pin_chat_message(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, disable_notification: bool = False, both_sides: bool = False, business_connection_id: str | None = None) -> Any | None:
        """
        Pin a message in a chat. In private chats it is pinned for both
        sides only with `both_sides`. Returns the service message announcing
        the pin (schema `message`), or `None` when Telegram sends
        none. `business_connection_id` pins in a business account's chat.
        """
    async def promote_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, privileges: "dict[str, Any]") -> None:
        """
        Promote or demote a member. `privileges` is a pyrogram
        `ChatPrivileges` object (all false == demote).
        """
    async def raw_invoke(self, /, request: SupportsGetItem[int, SupportsIndex]) -> tuple[int, bytes]:
        """
        Invoke a serialized raw TL request (constructor id + params, as
        `pyrogram.raw` objects write it) on the home DC; returns the
        response's constructor id and body bytes.
        """
    async def read_business_message(self, /, business_connection_id: str, chat_id: SupportsIndex, message_id: SupportsIndex) -> bool:
        """
        Mark a message a business account received, and those before it, as
        read on the account's behalf (`messages.readHistory` through the
        connection).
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
    async def recover_password(self, /, recovery_code: str) -> Any:
        """
        Sign in with the 2FA recovery code e-mailed by
        `send_recovery_code`. Returns the user as `user`.
        """
    async def refund_star_payment(self, /, user_id: SupportsIndex, telegram_payment_charge_id: str) -> None:
        """
        Refund a successful payment in Telegram Stars
        (`payments.refundStarsCharge`).
        """
    async def remove_business_account_profile_photo(self, /, business_connection_id: str, is_public: bool = False) -> bool:
        """
        Remove a business account's current profile photo, or with
        `is_public` its public one (`photos.updateProfilePhoto` with an empty
        photo, through the connection).
        """
    async def remove_my_profile_photo(self, /) -> bool:
        """
        Remove the account's current profile photo
        (`photos.updateProfilePhoto` with an empty photo); the previous one,
        if any, becomes the current.
        """
    async def rename_quick_reply(self, /, shortcut_id: SupportsIndex, name: str) -> bool:
        """
        Rename the quick reply `shortcut_id` to `name`
        (`messages.editQuickReplyShortcut`).
        """
    async def reorder_folders(self, /, order: SupportsGetItem[int, SupportsIndex]) -> bool:
        """
        Put the folders in `order`, `0` standing for the "All chats" list
        (`messages.updateDialogFiltersOrder`).
        """
    async def reorder_story_albums(self, /, chat_id: SupportsIndex, album_ids: SupportsGetItem[int, SupportsIndex]) -> bool:
        """
        Set the order of a chat's story albums.
        """
    async def reorder_usernames(self, /, order: SupportsGetItem[int, str], chat_id: SupportsIndex | None = None) -> bool:
        """
        Put the active usernames of the account, or of the channel or
        supergroup `chat_id`, in `order` (`account.reorderUsernames`,
        `channels.reorderUsernames`).
        """
    async def replace_sticker_in_set(self, /, user_id: SupportsIndex, old_sticker: str, sticker: Any, item: "dict[str, Any]") -> bool:
        """
        Replace the sticker `old_sticker` (a file_id) of a set owned by
        `user_id` with `sticker` and its `item`, in the same place
        (`stickers.replaceSticker`).
        """
    async def report_stories(self, /, chat_id: SupportsIndex, story_ids: SupportsGetItem[int, SupportsIndex], option: SupportsGetItem[int, SupportsIndex] = ..., message: str = ...) -> Any:
        """
        Report stories. Telegram answers with the options to choose from
        (call again with the chosen `option`), a request for a comment
        (`message`), or that the report is done; as schema `report_result`.
        """
    async def request_web_view_button(self, /, user_id: SupportsIndex, button: "dict[str, Any]") -> str:
        """
        Store a reply keyboard button (a `request_users`, `request_chat` or
        `request_managed_bot` one) for the user `user_id` to use from a
        Mini App (`bots.requestWebViewButton`). Returns the button's id.
        """
    async def resend_code(self, /, phone_number: str, phone_code_hash: str) -> Any:
        """
        Ask for the login code again, the way the last reply's `next_type`
        said. Returns the sent code as `send_code` does.
        """
    async def resolve_peer(self, /, chat_id: SupportsIndex) -> Any:
        """
        Resolve a marked (Bot API) chat id into `InputPeer` fields as
        (peer kind, bare id, access hash), for building raw requests.
        Raises `PEER_ID_INVALID` when Telegram does not know the peer.
        """
    async def resolve_username(self, /, username: str) -> Any | None:
        """
        Resolve a username (without the @) into chat, or `None` if it
        is not taken.
        """
    async def restrict_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, permissions: "dict[str, Any]", until_date: SupportsIndex | None = None) -> Any:
        """
        Restrict a member. `permissions` is a pyrogram `ChatPermissions`
        object (true == allowed). Returns the chat as `chat`.
        """
    async def save_file(self, /, media: Any, file_name: str | None = None, progress: Any | None = None) -> bytes:
        """
        Upload a local path or bytes and return the serialized raw
        `InputFile` (constructor id first) that raw requests take.
        `progress(read, total)` is called once per part (see
        `ProgressReader`).
        """
    async def save_gift(self, /, owned_gift_id: str, is_saved: bool) -> bool:
        """
        Show (`is_saved`) or hide a gift on its owner's profile
        (`payments.saveStarGift`).
        """
    async def save_prepared_inline_message(self, /, user_id: SupportsIndex, result: "dict[str, Any]", chat_types: SupportsGetItem[int, str]) -> Any:
        """
        Store an inline result (see `inline_results`) for the user
        `user_id` to send from a Mini App (`messages.savePreparedInlineMessage`),
        to the chat kinds `chat_types` names (`"users"`, `"bots"`, `"groups"`,
        `"channels"`; every kind when empty). Returns schema
        `{id, expiration_date}`.
        """
    async def search_global(self, /, query: str = ..., filter: str = ..., offset_date: SupportsIndex = 0, offset_chat_id: SupportsIndex | None = None, offset_id: SupportsIndex = 0, limit: SupportsIndex = 100) -> Any:
        """
        One page of a search across every chat as `{"count", "messages"}`,
        newest first. The next page starts after the previous page's
        last message: its date (`offset_date`), chat and id.
        """
    async def search_messages(self, /, chat_id: SupportsIndex, query: str = ..., filter: str = ..., offset: SupportsIndex = 0, limit: SupportsIndex = 100, from_user: SupportsIndex | None = None) -> Any:
        """
        One page of a chat's search results as `{"count", "messages"}`,
        newest first; `filter` is a `MessagesFilter` value and
        `from_user` limits the results to one sender.
        """
    async def search_posts(self, /, hashtag: str | None = None, query: str | None = None, offset_rate: SupportsIndex = 0, offset_chat_id: SupportsIndex | None = None, offset_id: SupportsIndex = 0, limit: SupportsIndex = 100) -> Any:
        """
        One page of public channel posts with `hashtag` or matching `query`
        as `{"count", "messages", "next_rate"}`, newest first
        (`channels.searchPosts`). The next page starts at the previous
        page's `next_rate`, after its last message's chat and id.
        """
    async def search_stories_page(self, /, hashtag: str | None = None, chat_id: SupportsIndex | None = None, offset: str = ..., limit: SupportsIndex = 100) -> Any:
        """
        One page of public stories with a hashtag or cashtag (in one chat
        only, with `chat_id`), as `{"count", "stories", "next_offset"}`;
        the next page starts at `next_offset`.
        """
    async def send_animation(self, /, chat_id: SupportsIndex, animation: Any, caption: str = "", unsave: bool = False, entities: "list[dict[str, Any]] | None" = None, has_spoiler: bool = False, duration: SupportsFloat | SupportsIndex = 0.0, width: SupportsIndex = 0, height: SupportsIndex = 0, thumb: Any | None = None, file_name: str | None = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress: Any | None = None) -> Any:
        """
        Send an animation (GIF). Returns the sent message (schema `message`).
        """
    async def send_audio(self, /, chat_id: SupportsIndex, audio: Any, caption: str = "", entities: "list[dict[str, Any]] | None" = None, duration: SupportsIndex = 0, performer: str | None = None, title: str | None = None, thumb: Any | None = None, file_name: str | None = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress: Any | None = None) -> Any:
        """
        Send an audio file. Returns the sent message (schema `message`).
        """
    async def send_cached_media(self, /, chat_id: SupportsIndex, file_id: str, caption: str = "", entities: "list[dict[str, Any]] | None" = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Send media already on Telegram's servers by `file_id`, whatever its
        type; thumbnail and chat-photo ids are refused as download-only.
        Returns the sent message.
        """
    async def send_chat_action(self, /, chat_id: SupportsIndex, action: str, business_connection_id: str | None = None) -> bool:
        """
        Broadcast a chat action ("typing", "upload_photo", ...) named by a
        `ChatAction`. Returns `True` on success. `business_connection_id`
        shows it on behalf of a business account.
        """
    async def send_checklist(self, /, chat_id: SupportsIndex, checklist: "dict[str, Any]", send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Send a checklist (`inputMediaTodo`): `checklist` carries the Bot
        API's `InputChecklist` fields, its entities already parsed. Returns
        the sent message.
        """
    async def send_code(self, /, phone_number: str) -> Any:
        """
        Request the login code for a user account (`auth.sendCode`).
        Returns `{"phone_code_hash", "type", "next_type", "timeout"}`.
        """
    async def send_contact(self, /, chat_id: SupportsIndex, phone_number: str, first_name: str, last_name: str | None = None, vcard: str | None = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Send a phone contact. Returns the sent message.
        """
    async def send_dice(self, /, chat_id: SupportsIndex, emoji: str = "🎲", send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Send an animated dice with the given emoji; Telegram rolls the value.
        Returns the sent message, value included.
        """
    async def send_document(self, /, chat_id: SupportsIndex, document: Any, thumb: Any | None = None, file_name: str | None = None, caption: str = "", entities: "list[dict[str, Any]] | None" = None, force_document: bool = False, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress: Any | None = None) -> Any:
        """
        Send a file as a document. `force_document` keeps Telegram from
        rendering it as another media kind. Returns the sent message.
        """
    async def send_game(self, /, chat_id: SupportsIndex, game_short_name: str, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Send one of this bot's games by short name (bots only). Returns the
        sent message.
        """
    async def send_gift(self, /, chat_id: SupportsIndex, gift_id: SupportsIndex, pay_for_upgrade: bool = False, text: str | None = None, entities: "list[dict[str, Any]] | None" = None) -> None:
        """
        Send a regular gift to a user or channel, paid in Telegram Stars
        (`inputInvoiceStarGift` through `payments.getPaymentForm` and
        `payments.sendStarsForm`). `pay_for_upgrade` also pays its upgrade;
        `text` with `entities` goes along with it.
        """
    async def send_invoice(self, /, chat_id: SupportsIndex, invoice: "dict[str, Any]", send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Send an invoice (`inputMediaInvoice`): `invoice` carries the Bot
        API's `sendInvoice` fields. Returns the sent message.
        """
    async def send_live_photo(self, /, chat_id: SupportsIndex, photo: Any, video: Any, photo_file_name: str | None = None, video_file_name: str | None = None, caption: str = "", has_spoiler: bool = False, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, entities: "list[dict[str, Any]] | None" = None, progress: Any | None = None) -> Any:
        """
        Send a live photo: the still `photo` with its short `video`, each a
        local path, raw bytes or a `file_id` (a photo's, a video's), never a
        URL. The video is uploaded first (`messages.uploadMedia`, `progress`
        following it) and rides on the photo media (`live_photo`). Returns
        the sent message.
        """
    async def send_location(self, /, chat_id: SupportsIndex, latitude: SupportsFloat | SupportsIndex, longitude: SupportsFloat | SupportsIndex, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, horizontal_accuracy: SupportsFloat | SupportsIndex | None = None, live_period: SupportsIndex | None = None, heading: SupportsIndex | None = None, proximity_alert_radius: SupportsIndex | None = None) -> Any:
        """
        Send a point on the map, `horizontal_accuracy` meters around it.
        With a `live_period` (seconds) it is a live location, updated with
        `edit_message_live_location`; `heading` and `proximity_alert_radius`
        apply to live ones only. Returns the sent message.
        """
    async def send_media_group(self, /, chat_id: SupportsIndex, items: SupportsGetItem[int, tuple[Any, Any | None, Any]], send_options: "dict[str, Any] | None" = None, covers: SupportsGetItem[int, Any | None] | None = None, live_videos: SupportsGetItem[int, Any | None] | None = None) -> Any:
        """
        Send an album. `items` holds one `(media, thumb, meta)` tuple
        per member; `meta` is the `InputMedia*` descriptor (`kind` of
        photo/video/audio/document, `has_spoiler`, dimensions/duration,
        `supports_streaming`, performer/title, `file_name`, `caption`,
        `entities`, `start_timestamp`); `covers`, when given, holds each
        member's video cover (or `None`), in order, and `live_videos` each
        live photo member's video (`kind` `live_photo`, its still photo the
        member's media). Returns the sent messages as a list, in order.
        """
    async def send_message(self, /, chat_id: SupportsIndex, text: str, send_options: "dict[str, Any] | None" = None, link_preview: bool = True, reply_markup: "dict[str, Any] | None" = None, entities: "list[dict[str, Any]] | None" = None, web_page: "dict[str, Any] | None" = None) -> Any:
        """
        Send a text message with the entities the Python layer parsed;
        `web_page` picks its link preview (see [`web_page_media`]).
        Returns the sent message.
        """
    async def send_message_draft(self, /, chat_id: SupportsIndex, draft_id: SupportsIndex, text: str, entities: "list[dict[str, Any]] | None" = None, message_thread_id: SupportsIndex | None = None, can_stop: bool = False, keep_on_stop: bool = False) -> bool:
        """
        Stream a partial message to a private chat while it is being
        generated (`messages.setTyping` with a `sendMessageTextDraftAction`
        whose `random_id` is `draft_id`). `can_stop` shows the user a button
        to stop the drafts, `keep_on_stop` keeps the draft when it is
        pressed. Returns `True` on success.
        """
    async def send_paid_media(self, /, chat_id: SupportsIndex, star_count: SupportsIndex, items: SupportsGetItem[int, tuple[Any, Any | None, Any]], caption: str, entities: "list[dict[str, Any]] | None" = None, payload: str | None = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, covers: SupportsGetItem[int, Any | None] | None = None, live_videos: SupportsGetItem[int, Any | None] | None = None) -> Any:
        """
        Send photos and videos that users pay `star_count` Telegram Stars to
        see (`inputMediaPaidMedia`). `items` holds one `(media, thumb, meta)`
        tuple per photo or video, as `send_media_group` takes them, with the
        video covers in `covers` and the live photos' videos in `live_videos`; `caption` and `entities` caption the whole
        message, and `payload` comes back with each purchase. Returns the sent
        message.
        """
    async def send_paid_reaction(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, star_count: SupportsIndex, anonymous: bool | None = None) -> bool:
        """
        Add `star_count` Telegram Stars of paid reaction to a channel post
        (`messages.sendPaidReaction`). `anonymous` hides the sender from
        the post's top reactors (`False` shows it); `None` keeps the
        account's last choice.
        """
    async def send_photo(self, /, chat_id: SupportsIndex, photo: Any, file_name: str | None = None, caption: str = "", has_spoiler: bool = False, ttl_seconds: SupportsIndex | None = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, entities: "list[dict[str, Any]] | None" = None, progress: Any | None = None) -> Any:
        """
        Send a photo from a local path, raw bytes (uploaded as `file_name`),
        an HTTP(S) URL or a photo `file_id`. Returns the sent message.
        """
    async def send_poll(self, /, chat_id: SupportsIndex, question: str, options: SupportsGetItem[int, str], is_anonymous: bool = True, quiz: bool = False, allows_multiple_answers: bool = False, correct_option_id: SupportsIndex | None = None, solution: str | None = None, solution_entities: "list[dict[str, Any]] | None" = None, open_period: SupportsIndex | None = None, close_date: SupportsIndex | None = None, is_closed: bool = False, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, extras: "dict[str, Any] | None" = None, media: "list[tuple[Any, Any | None, dict[str, Any]]] | None" = None, live_videos: SupportsGetItem[int, Any | None] | None = None) -> Any:
        """
        Send a poll. `options` are the answer texts;
        `correct_option_id` is a 0-based option index; `solution` and
        `solution_entities` are the quiz explanation; `close_date` is a
        unix timestamp. Option counts and lengths are left to Telegram to
        validate. `extras` holds what polls carry past Pyrogram 2.0.106:
        entities of the question and options, every correct option, the
        newer poll settings, a description sent as the message's text, and
        the media of the poll, its explanation and its options, whose files
        are the `media` items (as `send_media_group` takes them, with
        `live_videos` for live photos). Returns the sent message.
        """
    async def send_reaction(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, reactions: "list[dict[str, Any]] | None" = None, big: bool = False, add_to_recent: bool = False) -> bool:
        """
        Set the account's reactions on a message: `reactions` lists
        them (`{"emoji"}` or `{"custom_emoji_id"}`), and none (or an empty
        list) retracts ours. Returns `True` on success.
        """
    async def send_recovery_code(self, /) -> str:
        """
        E-mail a 2FA recovery code; returns the e-mail address pattern it
        went to.
        """
    async def send_resold_gift(self, /, name: str, new_owner_chat_id: SupportsIndex, star_count: SupportsIndex | None = None) -> bool:
        """
        Buy the unique gift named `name` from its seller for the chat
        `new_owner_chat_id`, paying up to `star_count` Telegram Stars
        (`inputInvoiceStarGiftResale`).
        """
    async def send_rich_message(self, /, chat_id: SupportsIndex, rich_message: "dict[str, Any]", media: SupportsGetItem[int, tuple[Any, Any | None, Any]] | None = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Send a rich message (`messages.sendMessage` with `rich_message`, or
        `ephemeral.sendMessage` for an ephemeral send): `rich_message` is
        the Bot API's `InputRichMessage` (blocks, or Markdown or HTML the
        server parses), and `media` holds the `(media, thumb, meta)` tuple
        of each file its media blocks and `tg://` links name, by index.
        Returns the sent message.
        """
    async def send_rich_message_draft(self, /, chat_id: SupportsIndex, draft_id: SupportsIndex, rich_message: "dict[str, Any]", media: SupportsGetItem[int, tuple[Any, Any | None, Any]] | None = None, message_thread_id: SupportsIndex | None = None, can_stop: bool = False, keep_on_stop: bool = False) -> bool:
        """
        Stream a partial rich message to a private chat while it is being
        generated (`messages.setTyping` with an
        `inputSendMessageRichMessageDraftAction` whose `random_id` is
        `draft_id`); `rich_message` and `media` are as in
        `send_rich_message`. `can_stop` shows the user a button to stop the
        drafts, `keep_on_stop` keeps the draft when it is pressed. Returns
        `True` on success.
        """
    async def send_sticker(self, /, chat_id: SupportsIndex, sticker: Any, file_name: str | None = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress: Any | None = None) -> Any:
        """
        Send a static `.webp` or animated `.tgs` sticker. Returns the sent
        message.
        """
    async def send_story(self, /, chat_id: SupportsIndex, media: Any, thumb: Any | None, meta: "dict[str, Any]", privacy: "dict[str, Any]", period: SupportsIndex | None = None, pinned: bool = True, protect_content: bool = False, areas: "list[dict[str, Any]] | None" = None, music_file_id: str | None = None, album_ids: SupportsGetItem[int, SupportsIndex] | None = None, forward_from_chat_id: SupportsIndex | None = None, forward_from_story_id: SupportsIndex | None = None, forward_modified: bool = False) -> Any | None:
        """
        Post a story as the account or a channel it may post in.
        `(media, thumb, meta)` is the `InputMediaPhoto`/`InputMediaVideo`
        descriptor (with its caption), `privacy` who may see it, and
        `period` how many seconds it stays up. Returns the story as schema
        `story` (`None` if the reply carried none). `areas` lists
        its clickable areas, `music_file_id` the audio it plays, `album_ids`
        the albums it joins; `forward_from_chat_id` and
        `forward_from_story_id` make it a repost (`forward_modified` when
        its caption or areas changed).
        """
    async def send_story_message(self, /, chat_id: SupportsIndex, from_chat_id: SupportsIndex, story_id: SupportsIndex, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Share a story of `from_chat_id` in a chat, as a message. Returns the
        sent message.
        """
    async def send_story_reaction(self, /, chat_id: SupportsIndex, story_id: SupportsIndex, reaction: "dict[str, Any] | None" = None, add_to_recent: bool = True) -> None:
        """
        React to a story (`reaction` `{"emoji"}` or
        `{"custom_emoji_id"}`), or take the reaction back (`None`).
        """
    async def send_venue(self, /, chat_id: SupportsIndex, latitude: SupportsFloat | SupportsIndex, longitude: SupportsFloat | SupportsIndex, title: str, address: str, foursquare_id: str = "", foursquare_type: str = "", send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Send a venue. Returns the sent message.
        """
    async def send_video(self, /, chat_id: SupportsIndex, video: Any, caption: str = "", entities: "list[dict[str, Any]] | None" = None, has_spoiler: bool = False, ttl_seconds: SupportsIndex | None = None, duration: SupportsFloat | SupportsIndex = 0.0, width: SupportsIndex = 0, height: SupportsIndex = 0, thumb: Any | None = None, file_name: str | None = None, supports_streaming: bool = True, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress: Any | None = None, cover: Any | None = None, start_timestamp: SupportsIndex | None = None) -> Any:
        """
        Send a video. Returns the sent message (schema `message`). `cover`
        (a photo, in any of the media input forms) shows before it plays, and
        it starts playing at `start_timestamp` seconds.
        """
    async def send_video_note(self, /, chat_id: SupportsIndex, video_note: Any, duration: SupportsIndex = 0, length: SupportsIndex = 1, thumb: Any | None = None, file_name: str | None = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress: Any | None = None) -> Any:
        """
        Send a round video note, `length` pixels square. URLs are rejected.
        Returns the sent message.
        """
    async def send_voice(self, /, chat_id: SupportsIndex, voice: Any, caption: str = "", entities: "list[dict[str, Any]] | None" = None, duration: SupportsIndex = 0, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None, progress: Any | None = None) -> Any:
        """
        Send a voice note. Returns the sent message (schema `message`).
        """
    async def send_vote(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, options: SupportsGetItem[int, SupportsGetItem[int, SupportsIndex]]) -> Any | None:
        """
        Vote in a poll with the given options' data (none retracts the
        vote). Returns the updated poll as `poll`, or `None` when the
        reply carries no poll.
        """
    async def send_widget(self, /, chat_id: SupportsIndex, widget: "dict[str, Any]", caption: str = "", entities: "list[dict[str, Any]] | None" = None, send_options: "dict[str, Any] | None" = None, reply_markup: "dict[str, Any] | None" = None) -> Any:
        """
        Send an HTML widget: `widget` carries the Bot API's `sendWidget`
        fields (`inputMediaWidget`), or a shared widget's `widget_id` and
        `chat_data` to send it again (`inputMediaWidgetId`); `caption` and
        `entities` are its caption. Returns the sent message.
        """
    async def set_administrator_title(self, /, chat_id: SupportsIndex, user_id: SupportsIndex, title: str) -> None:
        """
        Set the custom title of a supergroup owner or administrator, keeping
        their rights; anyone else raises `ValueError`.
        """
    async def set_birthdate(self, /, day: SupportsIndex | None = None, month: SupportsIndex | None = None, year: SupportsIndex | None = None) -> bool:
        """
        Set the account's birthday (the year is optional), or with no `day`
        remove it (`account.updateBirthday`).
        """
    async def set_bot_commands(self, /, commands: "list[dict[str, Any]]", scope: "dict[str, Any]", language_code: str = ...) -> bool:
        """
        Set the bot's command list (`[{"command", "description"}]`) for a
        scope and language.
        """
    async def set_bot_default_privileges(self, /, privileges: "dict[str, Any]", for_channels: bool = False) -> bool:
        """
        Set the admin rights the bot suggests when added to groups, or with
        `for_channels` to channels (`privileges` is a pyrogram
        `ChatPrivileges` object).
        """
    async def set_bot_info(self, /, language_code: str, name: str | None = None, about: str | None = None, description: str | None = None) -> bool:
        """
        Set the bot's own name, short description (`about`) or description
        for the users of `language_code` (all users without a dedicated one
        when empty), through `bots.setBotInfo`. Only the fields given change;
        an empty string removes the dedicated value for the language.
        """
    async def set_bot_settings(self, /, settings: "dict[str, Any]") -> bool:
        """
        Change the bot's own settings (`bots.setBotSettings`): the keys of
        `settings` are the Bot API's `setMySettings` parameters, and the
        ones left out stay as they are. Nothing is sent when none is given.
        """
    async def set_business_account_bio(self, /, business_connection_id: str, bio: str) -> bool:
        """
        Change a business account's bio (`account.updateProfile` through the
        connection); an empty one removes it.
        """
    async def set_business_account_gift_settings(self, /, business_connection_id: str, show_gift_button: bool, accepted_gift_types: "dict[str, Any]") -> bool:
        """
        Set which gifts a business account accepts and whether its gift
        button always shows: the account's global privacy settings are read
        and written back with only the gift fields changed, through the
        connection (`account.setGlobalPrivacySettings` replaces them whole).
        """
    async def set_business_account_name(self, /, business_connection_id: str, first_name: str, last_name: str) -> bool:
        """
        Change a business account's first and last name
        (`account.updateProfile` through the connection).
        """
    async def set_business_account_profile_photo(self, /, business_connection_id: str, photo: Any | None = None, video: Any | None = None, main_frame_timestamp: SupportsFloat | SupportsIndex | None = None, is_public: bool = False) -> bool:
        """
        Upload a business account's new profile photo, or with `video` an
        animated one whose frame at `main_frame_timestamp` seconds is the
        still (`photos.uploadProfilePhoto` for the account's user, as TDLib
        sends it). `is_public` sets the photo shown to those the main one is
        hidden from. Each is a local path or bytes.
        """
    async def set_business_account_username(self, /, business_connection_id: str, username: str) -> bool:
        """
        Change a business account's username (`account.updateUsername`
        through the connection); an empty one removes it.
        """
    async def set_business_away_message(self, /, settings: "dict[str, Any] | None" = None) -> bool:
        """
        Set the away message the business answers with while away, or with
        `None` turn it off (`account.updateBusinessAwayMessage`).
        """
    async def set_business_greeting_message(self, /, settings: "dict[str, Any] | None" = None) -> bool:
        """
        Set the greeting message the business sends to new or returning
        chats, or with `None` turn it off
        (`account.updateBusinessGreetingMessage`).
        """
    async def set_business_intro(self, /, title: str | None = None, message: str | None = None, sticker: str | None = None) -> bool:
        """
        Set the start page shown in empty chats with the business: a title,
        a text and optionally a sticker (a file_id); with none of them the
        intro is removed (`account.updateBusinessIntro`).
        """
    async def set_business_location(self, /, address: str | None = None, latitude: SupportsFloat | SupportsIndex | None = None, longitude: SupportsFloat | SupportsIndex | None = None) -> bool:
        """
        Set the business's address, optionally with its point on the map,
        or with no `address` remove it (`account.updateBusinessLocation`).
        """
    async def set_business_opening_hours(self, /, opening_hours: "dict[str, Any] | None" = None) -> bool:
        """
        Set the business's opening hours, or with `None` remove them
        (`account.updateBusinessWorkHours`).
        """
    async def set_chat_description(self, /, chat_id: SupportsIndex, description: str) -> None:
        """
        Set the description of a group or channel; a user raises
        `ValueError`.
        """
    async def set_chat_emoji_status(self, /, chat_id: SupportsIndex, custom_emoji_id: SupportsIndex | None = None, until_date: SupportsIndex | None = None) -> None:
        """
        Set a channel's emoji status (a custom emoji id, optionally until a
        date), or with no emoji clear it (`channels.updateEmojiStatus`).
        """
    async def set_chat_menu_button(self, /, chat_id: SupportsIndex | None, button: "dict[str, Any]") -> None:
        """
        Set the bot's menu button in one private chat, or (no `chat_id`) the
        default for every chat.
        """
    async def set_chat_permissions(self, /, chat_id: SupportsIndex, permissions: "dict[str, Any]") -> Any:
        """
        Set the default member permissions of a group (`permissions` is
        a pyrogram `ChatPermissions` object). Returns the chat as `chat`.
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
    async def set_chat_sticker_set(self, /, chat_id: SupportsIndex, name: str | None) -> None:
        """
        Set the sticker set of a supergroup by its short name, or remove it
        with `None` (`channels.setStickers`).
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
    async def set_custom_emoji_sticker_set_thumbnail(self, /, name: str, custom_emoji_id: SupportsIndex | None = None) -> bool:
        """
        Make the custom emoji `custom_emoji_id` the thumbnail of the custom
        emoji set `name` (`stickers.setStickerSetThumb` with
        `thumb_document_id`); none drops it, and the set shows its first
        custom emoji.
        """
    async def set_custom_verification(self, /, chat_id: SupportsIndex, enabled: bool, custom_description: str | None = None, entities: "list[dict[str, Any]] | None" = None) -> bool:
        """
        Verify a user or chat on behalf of the bot's organization, with an
        optional `custom_description` and its `entities`, or with `enabled`
        false remove the verification (`bots.setCustomVerification`).
        """
    async def set_emoji_status(self, /, custom_emoji_id: SupportsIndex | None = None, until_date: SupportsIndex | None = None) -> None:
        """
        Set the account's emoji status (a custom emoji id, optionally until
        a date), or with no emoji clear it.
        """
    async def set_game_score(self, /, user_id: SupportsIndex, score: SupportsIndex, chat_id: SupportsIndex, message_id: SupportsIndex, force: bool = False, edit_message: bool = True) -> Any | None:
        """
        Set a user's score in the game of a message. Returns the edited game
        message as `message`, or `None` when the message was not edited.
        """
    async def set_gift_resale_price(self, /, owned_gift_id: str, star_count: SupportsIndex) -> bool:
        """
        Put a unique gift up for resale at `star_count` Telegram Stars, or
        with 0 take it off sale (`payments.updateStarGiftPrice`).
        """
    async def set_global_privacy_settings(self, /, settings: "dict[str, Any]") -> Any:
        """
        Change some of the account's global privacy settings: the current
        ones are read and written back with only the given fields changed
        (`account.setGlobalPrivacySettings` replaces them whole). Returns
        the new settings as schema `global_privacy_settings`.
        """
    async def set_join_chat_results(self, /, query_id: SupportsIndex, result: str | None = None, web_app_url: str | None = None) -> bool:
        """
        Answer a join request query (`bots.setJoinChatResults`): `result` is
        `"approve"`, `"decline"` or `"queue"`, or with `web_app_url` the
        user is shown that Mini App first.
        """
    async def set_my_profile_photo(self, /, photo: Any | None = None, video: Any | None = None, main_frame_timestamp: SupportsFloat | SupportsIndex | None = None) -> bool:
        """
        Upload the bot's own new profile photo, or with `video` an animated
        one whose frame at `main_frame_timestamp` seconds is the still
        (`photos.uploadProfilePhoto`). Each is a local path or bytes.
        """
    async def set_passport_data_errors(self, /, user_id: SupportsIndex, errors: "list[dict[str, Any]]") -> None:
        """
        Tell a user that some of the Telegram Passport data they shared is
        wrong (`users.setSecureValueErrors`); they can't share it again until
        it is fixed.
        """
    async def set_personal_chat(self, /, chat_id: SupportsIndex | None = None) -> bool:
        """
        Show the channel `chat_id` on the account's profile, or with no
        `chat_id` stop showing one (`account.updatePersonalChannel`).
        """
    async def set_privacy(self, /, key: str, rules: "list[dict[str, Any]]") -> Any:
        """
        Replace the rules of the privacy setting `key` (a `PrivacyKey`
        value) and return the new ones as a list of schema `privacy_rule`
        (`account.setPrivacy`).
        """
    async def set_profile_photo(self, /, photo: Any | None = None, video: Any | None = None) -> bool:
        """
        Upload a new profile photo (or animated video) for the account; each
        is a local path or bytes.
        """
    async def set_saved_reaction_tag_title(self, /, reaction: "dict[str, Any]", title: str | None = None) -> bool:
        """
        Name the Saved Messages tag of `reaction` (`{"emoji"}` or
        `{"custom_emoji_id"}`) `title`, or remove its name when `None`
        (`messages.updateSavedReactionTag`).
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
    async def set_sticker_position_in_set(self, /, sticker: str, position: SupportsIndex) -> bool:
        """
        Move the sticker `sticker` (a file_id) to the zero-based `position`
        of its set (`stickers.changeStickerPosition`).
        """
    async def set_sticker_set_thumbnail(self, /, name: str, user_id: SupportsIndex, format: str, thumbnail: Any | None = None) -> bool:
        """
        Set the thumbnail of the sticker set `name`, owned by `user_id`
        (`stickers.setStickerSetThumb`): `thumbnail` (a local path, bytes, a
        URL or a file_id) in `format`, uploaded to the owner's chat; none
        drops it, and the set shows its first sticker.
        """
    async def set_sticker_set_title(self, /, name: str, title: str) -> bool:
        """
        Rename the sticker set `name` to `title` (`stickers.renameStickerSet`).
        """
    async def set_user_emoji_status(self, /, user_id: SupportsIndex, custom_emoji_id: SupportsIndex | None = None, until: SupportsIndex | None = None) -> bool:
        """
        Set the emoji status of a user who let the bot manage it
        (`bots.updateUserEmojiStatus`): the custom emoji `custom_emoji_id`
        until `until` (a Unix time), or none without an emoji.
        """
    async def set_username(self, /, username: str) -> None:
        """
        Set the account's username (an empty one removes it).
        """
    async def sign_in_bot(self, /, token: str) -> Any | None:
        """
        Sign in as a bot. Returns the bot user, or None if already signed in.
        """
    async def sign_in_user(self, /, phone_number: str, phone_code_hash: str, phone_code: str) -> Any:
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
    async def sign_up(self, /, phone_number: str, phone_code_hash: str, first_name: str, last_name: str = ...) -> Any:
        """
        Register a new account for a phone number whose code was sent.
        Returns the new user as `user`.
        """
    async def start_updates(self, /, catch_up: bool) -> None:
        """
        Begin pumping updates. `catch_up` also processes updates received while offline.
        """
    async def stop(self, /, updates_only: bool = False) -> None:
        """
        End the update stream (`next_updates` still returns the updates read
        before it), sync update state, close connections.
        `updates_only` leaves the sender pool alive so in-flight handler calls
        (e.g. replies) can still complete while the dispatcher drains.
        """
    async def stop_message_live_location(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, reply_markup: "dict[str, Any] | None" = None, business_connection_id: str | None = None) -> Any:
        """
        Stop updating a live location, leaving it where it last was.
        `business_connection_id` stops a business account's. Returns the
        edited message.
        """
    async def stop_poll(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, poll_id: SupportsIndex, reply_markup: "dict[str, Any] | None" = None) -> Any | None:
        """
        Close a poll (`poll_id` is its id), optionally swapping the
        message's inline keyboard. Returns the final poll as `poll`, or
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
    async def toggle_todo_completed(self, /, chat_id: SupportsIndex, message_id: SupportsIndex, completed: SupportsGetItem[int, SupportsIndex], incompleted: SupportsGetItem[int, SupportsIndex]) -> bool:
        """
        Mark tasks of a checklist as done (`completed`) or not done
        (`incompleted`), by their ids (`messages.toggleTodoCompleted`).
        """
    async def toggle_username(self, /, username: str, active: bool, chat_id: SupportsIndex | None = None) -> bool:
        """
        Show (`active`) or hide one of the usernames of the account, or of
        the channel or supergroup `chat_id` (`account.toggleUsername`,
        `channels.toggleUsername`).
        """
    async def transcribe_audio(self, /, chat_id: SupportsIndex, message_id: SupportsIndex) -> Any:
        """
        The text of the voice or video note `message_id`, as schema
        `transcribed_audio` (`messages.transcribeAudio`).
        """
    async def transfer_business_account_stars(self, /, business_connection_id: str, star_count: SupportsIndex) -> bool:
        """
        Move `star_count` Telegram Stars from a business account to the bot
        (`inputInvoiceBusinessBotTransferStars` through the connection's
        payment form).
        """
    async def transfer_gift(self, /, business_connection_id: str | None, owned_gift_id: str, new_owner_chat_id: SupportsIndex, star_count: SupportsIndex | None = None) -> bool:
        """
        Transfer a unique gift to another chat, a business account's through
        the connection (else the account's own): for free (`payments.transferStarGift`), or paying up
        to `star_count` Telegram Stars from the account
        (`inputInvoiceStarGiftTransfer`).
        """
    async def translate_messages(self, /, chat_id: SupportsIndex, message_ids: SupportsGetItem[int, SupportsIndex], to_language_code: str, tone: str | None = None) -> Any:
        """
        The texts of messages `message_ids` translated to
        `to_language_code`, in the style `tone` when given, as a list of
        schema `translated_text` in the same order (`messages.translateText`).
        """
    async def translate_text(self, /, text: str, to_language_code: str, entities: "list[dict[str, Any]] | None" = None, tone: str | None = None) -> Any:
        """
        `text` with `entities` translated to `to_language_code`, in the
        style `tone` when given, as schema `translated_text`
        (`messages.translateText`).
        """
    async def unban_chat_member(self, /, chat_id: SupportsIndex, user_id: SupportsIndex) -> None:
        """
        Unban a member (restore default permissions).
        """
    async def unpin_all_chat_messages(self, /, chat_id: SupportsIndex, message_thread_id: SupportsIndex | None = None) -> None:
        """
        Unpin every message in a chat, or in one forum topic of it. Telegram
        unpins a long list in batches, so the request repeats until nothing
        is left.
        """
    async def unpin_chat_message(self, /, chat_id: SupportsIndex, message_id: SupportsIndex = 0, business_connection_id: str | None = None) -> None:
        """
        Unpin one message (in a business account's chat with
        `business_connection_id`).
        """
    async def update_chat_color(self, /, chat_id: SupportsIndex, color: SupportsIndex | None = None, background_emoji_id: SupportsIndex | None = None, for_profile: bool = False) -> None:
        """
        Set a channel's or supergroup's name color (or with `for_profile`
        its profile color) to `color` with the pattern
        `background_emoji_id`, or reset it when both are `None`
        (`channels.updateColor`).
        """
    async def update_color(self, /, color: SupportsIndex | None = None, background_emoji_id: SupportsIndex | None = None, for_profile: bool = False) -> bool:
        """
        Set the account's name color (or with `for_profile` its profile
        color) to `color` with the pattern `background_emoji_id`, or reset
        it when both are `None` (`account.updateColor`).
        """
    async def update_connected_bot(self, /, bot_id: SupportsIndex, recipients: "dict[str, Any]", rights: "dict[str, Any] | None" = None, deleted: bool = False) -> bool:
        """
        Connect the bot `bot_id` to the business account, or change the
        chats it manages (`recipients`) and its `rights`; with `deleted`
        disconnect it (`account.updateConnectedBot`).
        """
    async def update_folder(self, /, folder_id: SupportsIndex, folder: "dict[str, Any] | None" = None, entities: "list[dict[str, Any]] | None" = None) -> bool:
        """
        Create or replace the folder `folder_id` with `folder` (its title's
        `entities` apart), or delete it when `folder` is `None`
        (`messages.updateDialogFilter`).
        """
    async def update_profile(self, /, first_name: str | None = None, last_name: str | None = None, bio: str | None = None) -> None:
        """
        Change the account's name and bio; `None` keeps a field.
        """
    async def update_story_album(self, /, chat_id: SupportsIndex, album_id: SupportsIndex, title: str | None = None, delete_story_ids: SupportsGetItem[int, SupportsIndex] | None = None, add_story_ids: SupportsGetItem[int, SupportsIndex] | None = None, order: SupportsGetItem[int, SupportsIndex] | None = None) -> Any:
        """
        Rename a story album, remove and add stories, or set their order;
        what is left `None` stays. Returns the album as schema
        `story_album`.
        """
    async def upgrade_gift(self, /, business_connection_id: str | None, owned_gift_id: str, keep_original_details: bool = False, star_count: SupportsIndex | None = None) -> bool:
        """
        Upgrade a regular gift to a unique one, a business account's through
        the connection (else the account's own): for free when its upgrade was prepaid
        (`payments.upgradeStarGift`), else paying up to `star_count` Telegram
        Stars from the account (`inputInvoiceStarGiftUpgrade`).
        `keep_original_details` keeps the gift's text, sender and receiver.
        """
    async def upload_sticker_file(self, /, user_id: SupportsIndex, sticker: Any, sticker_format: str) -> Any:
        """
        Upload a sticker file of `sticker_format` (`static`, `animated` or
        `video`) to the chat with `user_id`, the future set's owner, for use
        in sticker sets (`messages.uploadMedia`); schema `file`.
        """

def parse_command(text: str, prefixes: SupportsGetItem[int, str], commands: SupportsGetItem[int, str], username: str, case_sensitive: bool) -> tuple[str, list[str]] | None:
    """
    Parse a command out of `text` as `filters.command` does, trying
    `prefixes` and `commands` in order. Returns `(command, args)`, with the
    command as registered rather than as typed, or `None` if nothing matches.
    """

def srp_check_password(password: str, salt1: bytes, salt2: bytes, g: SupportsIndex, p: bytes, g_b: bytes) -> tuple[bytes, bytes]:
    """
    The SRP proof `(A, M1)` of knowing `password`, against the server's
    `p`, `g` and `g_b` (an `account.Password`'s `srp_B`).
    """

def srp_new_password(password: str, salt1: bytes, salt2: bytes, g: SupportsIndex, p: bytes) -> tuple[bytes, bytes]:
    """
    A new password's settings: `salt1` extended with 32 fresh random bytes
    (as the spec asks) and the verifier `g^x mod p` the password is stored
    as, after checking the server's `p` and `g`.
    """

def srp_password_hash(password: str, salt1: bytes, salt2: bytes) -> bytes:
    """
    The spec's `PH2(password, salt1, salt2)`: salted SHA-256 rounds around
    100 000 PBKDF2-HMAC-SHA512 iterations.
    """

def tl_schema() -> str:
    """
    The bundled TL schema (API and MTProto, layer `LAYER`) as JSON: every
    constructor with its id, namespace, parameters and category. The
    Python layer builds its `raw` types from it. Parsed once per process.
    """
