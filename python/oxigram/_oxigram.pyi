from collections.abc import Sequence
from typing import Any, Final, final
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
    def __new__(cls, /, api_id: int, api_hash: str, session_path: str) -> PyClient:
        """
        Open the session file, start the connection pool and connect to Telegram.
        """
    def answer_callback_query(self, /, query_id: int, text: str |None = None, show_alert: bool = False, url: str |None = None, cache_time: int = 0) -> None:
        """
        Answer an inline callback button press.
        """
    def answer_inline_query(self, /, query_id: int, results_json: str, cache_time: int = 5, is_personal: bool = False, next_offset: str |None = None, switch_pm_text: str |None = None, switch_pm_param: str |None = None) -> None:
        """
        Answer an inline query with a list of article results (JSON):
        `[{"title", "description"?, "message_text", "parse_mode"?}]`.
        """
    def ban_chat_member(self, /, chat_id: int, user_id: int, until_date: int |None = None) -> None:
        """
        Ban (and kick) a member. `until_date` is a unix timestamp, if any.
        
        Raw `channels.editBanned` / `messages.deleteChatUser` via
        `edit_banned_raw` — same wire calls as grammers' builder, with the
        reply's peers kept.
        """
    def delete_messages(self, /, chat_id: int, message_ids: Sequence[int]) -> int:
        """
        Delete messages; returns the number actually deleted.
        
        Raw `messages.deleteMessages` / `channels.deleteMessages` — the same
        calls grammers makes, but without the convenience layer in between.
        """
    def edit_message_text(self, /, chat_id: int, message_id: int, text: str, parse_mode: str = "markdown", link_preview: bool = True, reply_markup_json: str |None = None) -> str:
        """
        Edit the text of an existing message; returns the edited message JSON
        (schema `message`).
        
        Goes straight to the raw `messages.editMessage` — using the public
        parsers `InputMessage::markdown`/`html` run — so the reply, which
        carries the edited message, is not discarded on the way (grammers'
        convenience method returns nothing).
        """
    def get_chat_member(self, /, chat_id: int, user_id: int) -> str:
        """
        One chat member as `chat_member` JSON (status, user, privileges).
        
        Raw `channels.getParticipant` (supergroups/channels) /
        `messages.getFullChat` (basic groups) — `getFullChat` is the same
        request grammers' `get_permissions` makes for groups, but the
        participants and the user objects the wire returns are kept instead
        of being reduced to a permissions summary.
        """
    def get_chat_members(self, /, chat_id: int, filter: str |None = None, offset: int = 0, limit: int = 200) -> str:
        """
        One page of chat members as `{total, members}` JSON. `filter` is a
        pyrogram `ChatMembersFilter` value.
        """
    def get_chat_members_count(self, /, chat_id: int) -> int:
        """
        Number of members in a chat.
        
        Raw `channels.getParticipants` (the count comes with the response
        regardless of the page size) / `messages.getFullChat` for basic
        groups — the same figures grammers' `iter_participants().total()`
        reports, fetched with a one-item page instead of two hundred.
        """
    def get_me(self, /) -> str:
        """
        User JSON for the logged-in account.
        
        Raw `users.getUsers` with `inputUserSelf` — the same request
        grammers' `get_me` makes — with the full wire user kept.
        """
    def get_users(self, /, user_ids: Sequence[int]) -> str:
        """
        Fetch one or more users by marked id; returns a JSON array of `user`.
        """
    def is_authorized(self, /) -> bool:
        """
        True if the session's auth key has a signed-in account bound.
        
        Kept on grammers' method: it is a `updates.getState` probe whose
        reply (`updates.State`) is *intentionally* discarded — the update
        stream owns that state and seeds it from `bot_sign_in` — so there is
        no wire data to keep here.
        """
    def next_update(self, /) -> str |None:
        """
        Block until the next update arrives.
        Returns its JSON envelope, or None once `stop()` has been called.
        """
    def pin_chat_message(self, /, chat_id: int, message_id: int, both_sides: bool = False, silent: bool = False) -> None:
        """
        Pin a message in a chat.
        """
    def promote_chat_member(self, /, chat_id: int, user_id: int, privileges_json: str) -> None:
        """
        Promote or demote a member. `privileges_json` is a pyrogram
        `ChatPrivileges` object (all false == demote).
        
        Raw `channels.editAdmin` / `messages.editChatAdmin` via
        `edit_admin_raw` — same wire calls as grammers' builder, with the
        reply's peers kept.
        """
    def resolve_username(self, /, username: str) -> str |None:
        """
        Resolve a @username (without the @) into a chat JSON, caching its ref.
        
        Raw `contacts.resolveUsername`: the `resolvedPeer` carries the peer
        *and* its users/chats lists — all of them are ingested, like
        grammers' method does, but with the wire response in hand.
        """
    def restrict_chat_member(self, /, chat_id: int, user_id: int, permissions_json: str, until_date: int |None = None) -> None:
        """
        Restrict a member. `permissions_json` is a pyrogram `ChatPermissions`
        object (true == allowed).
        
        Raw `channels.editBanned` via `edit_banned_raw` — the flags grammers'
        builder sets, inverted the same way ("not allowed" == banned flag on).
        """
    def send_message(self, /, chat_id: int, text: str, parse_mode: str = "markdown", reply_to_message_id: int |None = None, link_preview: bool = True, reply_markup_json: str |None = None) -> str:
        """
        Send a text message; `parse_mode` is "markdown" | "html" | "none";
        `reply_markup_json` is the serialized inline keyboard, if any.
        
        Goes straight to the raw `messages.sendMessage` — same parsing as
        before, plus the mention-entity fix-up grammers' high-level send
        applies — so the whole reply envelope is kept: the peer lists are
        ingested (session + metadata caches) and the message JSON is built
        from what the wire echoed instead of grammers' reconstructed
        `Message`.
        """
    def send_photo(self, /, chat_id: int, photo: Any, file_name: str |None = None, caption: str = "", parse_mode: str = "markdown", has_spoiler: bool = False, ttl_seconds: int |None = None, disable_notification: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a photo; `photo` is one of Pyrogram's four input kinds — a
        local file path, raw bytes (uploaded under `file_name`), an HTTP(S)
        URL (fetched by Telegram), or an existing photo `file_id` — resolved
        in exactly Pyrogram's order (existing file, then URL, then file_id).
        Returns the sent message JSON (schema `message`), photo media included.
        
        Same raw-wire policy as `send_message`: only the upload mechanics go
        through grammers' `upload_stream` (chunking, md5, parallel big-file
        parts — its replies are bare bools, nothing schema-visible is
        dropped); the send itself is a raw `messages.sendMedia`, so the
        reply envelope's peer lists are ingested and the message JSON is
        built from what the wire echoed.
        """
    def sign_in_bot(self, /, token: str) -> str |None:
        """
        Sign in as a bot. Returns the bot user JSON, or None if already signed in.
        
        Kept on grammers' method: `auth.importBotAuthorization`'s lifecycle
        side-work (DC migration on 303, caching the self user into the
        session with `is_self`, seeding the update state) is the whole point
        of `bot_sign_in` — the wire reply (`auth.Authorization`) carries
        nothing beyond the user it already hands back.
        """
    def start_updates(self, /, catch_up: bool) -> None:
        """
        Begin pumping updates. `catch_up` also processes updates received while offline.
        
        Kept on grammers' `UpdateStream`: it is the update machinery itself
        (gap resolution, ordering, pts state) and it ingests every update's
        peer lists into the session on the way — nothing it receives is
        dropped before `next_update` sees it.
        """
    def stop(self, /, updates_only: bool = False) -> None:
        """
        Cancel any in-flight `next_update`, sync update state, close connections.
        `updates_only` leaves the sender pool alive so in-flight handler calls
        (e.g. replies) can still complete while the dispatcher drains.
        """
    def unban_chat_member(self, /, chat_id: int, user_id: int) -> None:
        """
        Unban a member (restore default permissions).
        
        The raw all-allowed `channels.editBanned` — "everything restored by
        default == unban" — with the reply's peers kept.
        """
    def unpin_all_chat_messages(self, /, chat_id: int) -> None:
        """
        Unpin every message in a chat.
        """
    def unpin_chat_message(self, /, chat_id: int, message_id: int) -> None:
        """
        Unpin one message.
        """

def build_session(target: str, home_dc_id: int, auth_key: "bytes", self_json: str |None, peers_json: str) -> str:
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

def parse_command(text: str, prefixes: Sequence[str], commands: Sequence[str], username: str, case_sensitive: bool) -> tuple[str, list[str]] |None:
    """
    Parse a Pyrogram command out of `text` (DESIGN.md §4.2).
    
    Mirrors `filters.command` exactly: `prefixes` and `commands` are tried in
    the given order; a command matches when the text starts with the prefix,
    then the command, then the bot `username` — with or without its `@`, or
    nothing — followed by whitespace or the end of the text. Arguments are
    then split honoring Pyrogram's quoting rules (quoted runs, escaped quotes
    and `\"` / `\'` unescaping).
    
    Returns `(command, args)` on a match — the *registered* command as
    iterated, not as typed — or `None` when nothing matches.
    """
