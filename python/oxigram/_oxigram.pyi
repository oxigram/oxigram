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
    async def answer_callback_query(self, /, query_id: int, text: str |None = None, show_alert: bool = False, url: str |None = None, cache_time: int = 0) -> None:
        """
        Answer an inline callback button press.
        """
    async def answer_inline_query(self, /, query_id: int, results_json: str, cache_time: int = 300, is_gallery: bool = False, is_personal: bool = False, next_offset: str |None = None, switch_pm_text: str |None = None, switch_pm_param: str |None = None) -> None:
        """
        Answer an inline query with a list of article results (JSON):
        `[{"title", "description"?, "id"?, "message_text", "entities"?,
        "no_webpage"?}]`, the entities already parsed by the Python layer.
        """
    async def ban_chat_member(self, /, chat_id: int, user_id: int, until_date: int |None = None) -> None:
        """
        Ban (and kick) a member. `until_date` is a unix timestamp, if any.
        
        Raw `channels.editBanned` / `messages.deleteChatUser` via
        `edit_banned_raw` — same wire calls as grammers' builder, with the
        reply's peers kept.
        """
    async def check_password(self, /, password: str) -> str:
        """
        Answer the 2FA password — grammers' `check_password` on a token
        built from a fresh raw `account.getPassword` (its SRP math is the
        one piece of 2FA worth keeping under one roof; the reply's user
        rides `complete_login` inside). A wrong password raises
        `PASSWORD_HASH_INVALID`, matching Pyrogram's `BadRequest`.
        """
    async def delete_messages(self, /, chat_id: int, message_ids: Sequence[int], revoke: bool = True) -> int:
        """
        Delete messages; returns the number actually deleted. `revoke`
        deletes them for everyone in private chats and basic groups;
        channel and supergroup deletions always are.
        """
    async def download_chunk(self, /, file_id: str, chunk_offset: int = 0, chunk_size: int = 524288) -> Any:
        """
        One chunk of a file_id's media, for streaming downloads
        (`Client.get_file` in the Python layer — Pyrogram's `get_file`
        generator counterpart). `chunk_offset` counts 512 KiB chunks back
        from the start (the size MTProto wants); `chunk_size` is clamped to
        the same 4 KiB..512 KiB bounds.
        """
    async def download_media(self, /, file_id: str, file_path: str |None = None) -> Any:
        """
        Download the media a file_id points at (Pyrogram's
        `download_media` surface): with `file_path` the bytes are streamed
        to that file (grammers' concurrent writer for big files) and the
        path is returned as a `str`; without it the bytes come back as
        `bytes` (Pyrogram's `in_memory=True`). Chunked/streaming downloads
        go through `download_chunk`.
        """
    async def edit_message_media(self, /, chat_id: int, message_id: int, media: Any, media_json: str, thumb: Any |None = None, caption: str |None = None, entities_json: str |None = None, reply_markup_json: str |None = None) -> str:
        """
        Replace a message's media (Pyrogram's `edit_message_media`); returns
        the edited message JSON (schema `message`), new media included.
        
        `media` is one of Pyrogram's four input kinds — a local file path,
        raw bytes, an HTTP(S) URL (fetched by Telegram) or an existing
        `file_id` — resolved in exactly Pyrogram's order (existing file,
        then URL, then file_id). `media_json` carries the `InputMedia*`
        descriptor: the kind and its per-kind fields (dimensions, duration,
        `has_spoiler`, performer/title, the upload `file_name`).
        
        A `caption` of `None` keeps the original caption — the wire's way
        of leaving the message text unset (Pyrogram's own contract: only
        an explicit caption is written, `""` included, which clears it).
        Local files and bytes follow Pyrogram's edit flow: they upload
        through `messages.uploadMedia` and the echoed id is what the raw
        `messages.editMessage` references.
        """
    async def edit_message_reply_markup(self, /, chat_id: int, message_id: int, reply_markup_json: str |None = None) -> str:
        """
        Edit only the reply markup of a message; returns the edited message
        JSON (schema `message`).
        
        A bare raw `messages.editMessage` — text, caption and media all
        unset, exactly Pyrogram's call — so the server swaps nothing but
        the keyboard.
        """
    async def edit_message_text(self, /, chat_id: int, message_id: int, text: str, link_preview: bool = True, reply_markup_json: str |None = None, entities_json: str |None = None) -> str:
        """
        Edit the text of an existing message; returns the edited message JSON
        (schema `message`).
        
        Goes straight to the raw `messages.editMessage` so the reply, which
        carries the edited message, is not discarded (grammers' convenience
        method returns nothing).
        """
    async def get_chat(self, /, chat_id: int) -> str:
        """
        Up-to-date chat information as `chat` JSON — the `peer_json` base
        fields plus the full-chat ones of Pyrogram's `get_chat`: `bio` for
        users; `description`, `members_count`, `invite_link`,
        `has_protected_content`, `sticker_set_name`, `can_set_sticker_set`
        and `linked_chat` for groups/channels; and `pinned_message_id` (the
        Python layer fetches the message itself, exactly Pyrogram's second
        `get_messages` call).
        
        Raw `users.getFullUser` / `messages.getFullChat` /
        `channels.getFullChannel` — the same per-peer-kind dispatch
        Pyrogram's `get_chat` makes — with the reply's peer lists ingested
        (session + metadata caches) and the chat object kept from the wire
        instead of being reconstructed, like every other method here.
        """
    async def get_chat_history(self, /, chat_id: int, limit: int = 100, offset: int = 0, offset_id: int = 0, offset_date: int = 0) -> str:
        """
        One page of a chat's history as a JSON array of `message`, newest
        first — the window `messages.getHistory` serves. The generator that
        pages through a whole history (advancing `offset_id` to each
        page's last message) lives in the Python layer, exactly Pyrogram's
        `get_chat_history`.
        
        `offset` is the wire's `add_offset` (negative values become useful
        once `offset_id`/`offset_date` pick a starting point) and
        `offset_date` a unix timestamp.
        """
    async def get_chat_history_count(self, /, chat_id: int) -> int:
        """
        The number of messages a chat holds — Pyrogram's
        `get_chat_history_count` figure: a one-message `messages.getHistory`
        window. Private chats and basic groups answer `messages.messages`
        (no count field — the wire limitation Pyrogram documents: the page
        length is all the server says there), supergroups and channels
        answer `channelMessages` with the real total.
        """
    async def get_chat_member(self, /, chat_id: int, user_id: int) -> str:
        """
        One chat member as `chat_member` JSON (status, user, privileges).
        
        Raw `channels.getParticipant` (supergroups/channels) /
        `messages.getFullChat` (basic groups) — `getFullChat` is the same
        request grammers' `get_permissions` makes for groups, but the
        participants and the user objects the wire returns are kept instead
        of being reduced to a permissions summary.
        """
    async def get_chat_members(self, /, chat_id: int, query: str = ..., filter: str = ..., offset: int = 0, limit: int = 200) -> str:
        """
        One page of chat members as `{total, members}` JSON. `filter` is a
        `ChatMembersFilter` value; `query` narrows the search, banned and
        restricted filters. Basic groups have no server-side filtering:
        they list every member, paged here.
        """
    async def get_chat_members_count(self, /, chat_id: int) -> int:
        """
        Number of members in a chat.
        
        Raw `channels.getParticipants` (the count comes with the response
        regardless of the page size) / `messages.getFullChat` for basic
        groups — the same figures grammers' `iter_participants().total()`
        reports, fetched with a one-item page instead of two hundred.
        """
    async def get_dialogs(self, /, offset_date: int = 0, offset_id: int = 0, offset_peer_id: int |None = None, limit: int = 100) -> str:
        """
        One page of the account's dialog list as a JSON array of `dialog`,
        newest first — the window `messages.getDialogs` serves. The
        generator that pages through the whole list (advancing the offsets
        to the last dialog's top message) lives in the Python layer,
        exactly Pyrogram's `get_dialogs`.
        
        `offset_peer_id` is the marked chat id of the peer the window
        starts at; `None` is the wire's `inputPeerEmpty` (the very
        beginning of the list).
        """
    async def get_dialogs_count(self, /, pinned_only: bool = False) -> int:
        """
        The number of dialogs the account has — Pyrogram's
        `get_dialogs_count` figure: a one-dialog `messages.getDialogs`
        window (`messages.dialogs` carries no count, so the page length is
        all it says), or `messages.getPinnedDialogs`'s dialog list length
        when `pinned_only` is set.
        """
    async def get_me(self, /) -> str:
        """
        User JSON for the logged-in account.
        
        Raw `users.getUsers` with `inputUserSelf` — the same request
        grammers' `get_me` makes — with the full wire user kept.
        """
    async def get_messages(self, /, chat_id: int, message_ids: Sequence[int] |None = None, reply_to_message_ids: Sequence[int] |None = None) -> str:
        """
        Fetch messages by id as a JSON array of `message`: `message_ids`
        fetches the messages themselves, `reply_to_message_ids` the
        messages those ids reply to (Pyrogram's `get_messages` contract —
        the `replies` chaining lives in the Python layer, like Pyrogram's).
        
        Raw `messages.getMessages` / `channels.getMessages` — the same
        split by peer kind Pyrogram makes: private chats and basic groups
        share the account's global id sequence, so `messages.getMessages`
        needs no peer, while supergroups and channels number their
        messages per channel and take the `InputChannel`. The reply's peer
        lists are ingested (session + metadata caches) and every message
        is built from the raw wire (`messages.Messages` envelope).
        """
    async def get_password_hint(self, /) -> str |None:
        """
        The hint of the pending 2FA password, if any.
        """
    async def get_users(self, /, user_ids: Sequence[int]) -> str:
        """
        Fetch one or more users by marked id; returns a JSON array of `user`.
        """
    async def is_authorized(self, /) -> bool:
        """
        True if the session's auth key has a signed-in account bound.
        
        Kept on grammers' method: it is a `updates.getState` probe whose
        reply (`updates.State`) is *intentionally* discarded — the update
        stream owns that state and seeds it from `bot_sign_in` — so there is
        no wire data to keep here.
        """
    async def next_update(self, /) -> Any |None:
        """
        Block until the next update arrives.
        
        Returns its schema envelope as a **dict** — the direct-dict hot
        path: the exact schema v1 the JSON strings carry, built straight as
        Python objects instead of serialize-then-parse (the boundary stays
        JSON text for every cold path, so a future daemon-mode core can
        serve both from one converter). Returns `None` once `stop()` has
        been called. A Python-side cancellation of the awaiting coroutine
        drops the spawned task's awaiter; the task itself still ends
        promptly (the `stop()` oneshot or the next update) and the
        `StreamGuard` returns the stream either way.
        """
    async def pin_chat_message(self, /, chat_id: int, message_id: int, disable_notification: bool = False, both_sides: bool = False) -> str |None:
        """
        Pin a message in a chat. In private chats it is pinned for both
        sides only with `both_sides`. Returns the service message announcing
        the pin as JSON (schema `message`), or `None` when Telegram sends
        none.
        """
    async def promote_chat_member(self, /, chat_id: int, user_id: int, privileges_json: str) -> None:
        """
        Promote or demote a member. `privileges_json` is a pyrogram
        `ChatPrivileges` object (all false == demote).
        
        Raw `channels.editAdmin` / `messages.editChatAdmin` via
        `edit_admin_raw` — same wire calls as grammers' builder, with the
        reply's peers kept.
        """
    async def raw_invoke(self, /, request: Sequence[int]) -> tuple[int, bytes]:
        """
        The raw-TL escape hatch: invoke a pre-serialized request
        (constructor id + params, exactly the bytes `pyrogram.raw` objects
        write) on the session's home DC and return the response's
        constructor id and body. No retry policy, no schema — whatever the
        wire says, verbatim.
        """
    async def resolve_peer(self, /, chat_id: int) -> str:
        """
        Resolve a marked (Bot API) chat id into the raw `InputPeer` fields
        — Pyrogram's `resolve_peer`, the companion of `raw_invoke`. The
        JSON carries the peer kind, its bare id and its access hash, i.e.
        exactly what `InputPeerUser` / `InputPeerChat` / `InputPeerChannel`
        take, so the Python layer can build the raw object its `invoke`
        calls need.
        
        The cache goes first (a peer seen in an update or a send costs
        nothing); a miss resolves over the raw wire — the same
        `users.getUsers` / `messages.getChats` / `channels.getChannels`
        ambient re-fetch Pyrogram does — and the resolved ref is cached so
        the round trip happens once. `PEER_ID_INVALID` surfaces when
        Telegram does not know the peer (never seen, deleted account,
        wrong prefix).
        """
    async def resolve_username(self, /, username: str) -> str |None:
        """
        Resolve a @username (without the @) into a chat JSON, caching its ref.
        
        Raw `contacts.resolveUsername`: the `resolvedPeer` carries the peer
        *and* its users/chats lists — all of them are ingested, like
        grammers' method does, but with the wire response in hand.
        """
    async def restrict_chat_member(self, /, chat_id: int, user_id: int, permissions_json: str, until_date: int |None = None) -> None:
        """
        Restrict a member. `permissions_json` is a pyrogram `ChatPermissions`
        object (true == allowed).
        
        Raw `channels.editBanned` via `edit_banned_raw` — the flags grammers'
        builder sets, inverted the same way ("not allowed" == banned flag on).
        """
    async def send_animation(self, /, chat_id: int, animation: Any, caption: str = "", unsave: bool = False, entities_json: str |None = None, has_spoiler: bool = False, duration: float = 0.0, width: int = 0, height: int = 0, thumb: Any |None = None, file_name: str |None = None, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send an animation (GIF). Returns the sent message JSON (schema `message`).
        """
    async def send_audio(self, /, chat_id: int, audio: Any, caption: str = "", entities_json: str |None = None, duration: int = 0, performer: str |None = None, title: str |None = None, thumb: Any |None = None, file_name: str |None = None, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send an audio file. Returns the sent message JSON (schema `message`).
        """
    async def send_cached_media(self, /, chat_id: int, file_id: str, caption: str = "", entities_json: str |None = None, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send any media stored on Telegram's servers using a `file_id` —
        Pyrogram's `send_cached_media` / `get_input_media_from_file_id` with
        no expected type: photo-family ids answer an `inputMediaPhoto`,
        document-family ids an `inputMediaDocument` (whichever send method
        the media belongs to, done for you); thumbnails and chat photos are
        refused as download-only. Returns the sent message JSON (schema
        `message`), the media included.
        
        The caption parses like every send's — the entity list the Python
        layer's parser produced overrides the parse mode — and the send goes
        through the shared media core, so the echo's peer lists are ingested
        and the message JSON is built from what the wire echoed.
        """
    async def send_chat_action(self, /, chat_id: int, action: str) -> bool:
        """
        Tell the other party something is happening on our side —
        `messages.setTyping` with the `SendMessageAction` a `ChatAction`
        names, Pyrogram's exact mapping (upload/history actions carry
        `progress=0`). Returns `True` on success, Pyrogram's contract.
        """
    async def send_code(self, /, phone_number: str) -> str:
        """
        Request the login code for a user account — raw `auth.sendCode`, the
        classic phone flow Pyrogram 2.0.106 uses (no QR/login-token flow).
        Returns a `sent_code` JSON: `{"phone_code_hash", "type", "timeout"}`.
        
        The 303 `PHONE_MIGRATE_X` migration (reconnect on the phone's home
        DC, export auth, retry) is replicated from grammers' own
        `request_login_code` — its `LoginToken` keeps the code hash
        crate-private, and Pyrogram's `sign_in(phone, hash, code)` surface
        needs the hash in the open.
        """
    async def send_contact(self, /, chat_id: int, phone_number: str, first_name: str, last_name: str |None = None, vcard: str |None = None, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a phone contact — `messages.sendMedia` with an
        `inputMediaContact`, Pyrogram's exact mapping (a missing last name
        or vcard becomes the empty string the wire wants). Returns the sent
        message JSON (schema `message`), the contact media included.
        
        Same raw-wire policy as `send_message`: the send itself is a raw
        `messages.sendMedia`, so the reply envelope's peer lists are
        ingested and the message JSON is built from what the wire echoed.
        """
    async def send_dice(self, /, chat_id: int, emoji: str = "🎲", disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send an animated dice — `messages.sendMedia` with an `inputMediaDice`
        carrying the emoji (🎲 default, the six Telegram supports). The
        value is Telegram's to roll; the echo carries it. Returns the sent
        message JSON (schema `message`), the dice media included.
        
        Same raw-wire policy as `send_message`: the send itself is a raw
        `messages.sendMedia`, so the reply envelope's peer lists are
        ingested and the message JSON is built from what the wire echoed.
        """
    async def send_document(self, /, chat_id: int, document: Any, thumb: Any |None = None, file_name: str |None = None, caption: str = "", entities_json: str |None = None, force_document: bool = False, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a document (a file, sent as-is). `document` follows
        Pyrogram's four input kinds; `force_document` stops Telegram from
        re-rendering it as something else (photos sent as documents).
        Returns the sent message JSON (schema `message`).
        """
    async def send_game(self, /, chat_id: int, game_short_name: str, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a game (bot-only) — `messages.sendMedia` with an
        `inputMediaGame` referencing our own bot's short name, Pyrogram's
        exact mapping (`inputGameShortName` with `inputUserSelf` as the
        bot). Returns the sent message JSON (schema `message`), the game
        media included.
        
        Same raw-wire policy as `send_message`: the send itself is a raw
        `messages.sendMedia`, so the reply envelope's peer lists are
        ingested and the message JSON is built from what the wire echoed.
        """
    async def send_location(self, /, chat_id: int, latitude: float, longitude: float, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a point on the map — `messages.sendMedia` with an
        `inputMediaGeoPoint`, Pyrogram's exact mapping (a bare
        `inputGeoPoint`, no accuracy radius). Returns the sent message JSON
        (schema `message`), the location media included.
        
        Same raw-wire policy as `send_message`: the send itself is a raw
        `messages.sendMedia`, so the reply envelope's peer lists are
        ingested and the message JSON is built from what the wire echoed.
        """
    async def send_media_group(self, /, chat_id: int, items: Sequence[tuple[Any, Any |None, str]], disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None) -> str:
        """
        Send a group of photos or videos as an album — Pyrogram's
        `send_media_group` over the raw `messages.sendMultiMedia`: each
        `InputMedia*` member is resolved like Pyrogram does (local files,
        bytes and URLs round-trip through `messages.uploadMedia` and the
        fresh id is what the album references; `file_id`s re-send
        statelessly), and every member's caption rides its own
        `inputSingleMedia` with the entity list the Python layer's parser
        produced.
        
        `items` carries one `(media, thumb, meta_json)` tuple per member —
        `meta_json` is the descriptor: `kind` (photo/video/audio/document),
        `has_spoiler`, dimensions/duration, `supports_streaming`,
        performer/title, the upload `file_name`, and the parsed caption
        (`caption` + `entities_json`).
        
        Returns the sent messages as a JSON list (schema `message`, in
        send order), the echo's peer lists ingested. Telegram judges the
        member count (2–10) and lengths — invalid groups come back as the
        mapped RPC errors.
        """
    async def send_message(self, /, chat_id: int, text: str, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, link_preview: bool = True, reply_markup_json: str |None = None, entities_json: str |None = None) -> str:
        """
        Send a text message with the entity list the Python layer parsed;
        `reply_markup_json` is the serialized inline keyboard, if any.
        
        Goes straight to the raw `messages.sendMessage` so the whole reply
        envelope is kept: the peer lists are ingested and the message JSON
        is built from what the wire echoed.
        """
    async def send_photo(self, /, chat_id: int, photo: Any, file_name: str |None = None, caption: str = "", has_spoiler: bool = False, ttl_seconds: int |None = None, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None, entities_json: str |None = None) -> str:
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
    async def send_poll(self, /, chat_id: int, question: str, options_json: str, is_anonymous: bool = True, quiz: bool = False, allows_multiple_answers: bool = False, correct_option_id: int |None = None, solution: str |None = None, solution_entities_json: str |None = None, open_period: int |None = None, close_date: int |None = None, is_closed: bool = False, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a native poll — `messages.sendMedia` with an `inputMediaPoll`,
        the Pyrogram-compatible argument mapping (Pyrogram's senders pass
        the flags verbatim; Telegram itself rejects bad option counts and
        lengths, which surfaces as the mapped RPC error).
        
        - `options_json` is the JSON list of answer texts (`["Yes", "No"]`),
          the wire's `Vector<PollAnswer>` (each text a layer-227
          `TextWithEntities`, plain strings in Pyrogram's layer).
        - `is_anonymous` inverts into `public_voters`, exactly Pyrogram's
          `public_voters=not is_anonymous`.
        - `correct_option_id` is the 0-based option index — layer 227 takes
          it as `Vector<int>` (Pyrogram's layer sent the option bytes).
        - `solution`/`solution_entities_json` carry the quiz explanation,
          `open_period` maps to the wire's `close_period`, and a `close_date`
          is a unix timestamp.
        
        Returns the sent message JSON (schema `message`), poll media
        included — via the shared media send core, so the echo's peer lists
        are ingested and the message is built from what the wire echoed.
        """
    async def send_reaction(self, /, chat_id: int, message_id: int, emoji: str = "", big: bool = False) -> bool:
        """
        Send (or, with an empty `emoji`, retract) a reaction on a message —
        `messages.sendReaction` with a single emoji reaction, Pyrogram's
        exact mapping. Returns `True` on success, Pyrogram's contract.
        """
    async def send_sticker(self, /, chat_id: int, sticker: Any, file_name: str |None = None, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a static `.webp` or animated `.tgs` sticker — the document
        family's sticker tier, Pyrogram's exact mapping: a plain uploaded
        document with just a filename attribute (Telegram marks it a
        sticker from the mime, `image/webp` as the fallback), URLs fetched
        by Telegram, and sticker `file_id`s re-sent statelessly. Pyrogram's
        signature carries no caption and no spoiler — the wire message is
        empty. Returns the sent message JSON (schema `message`), the
        sticker media included.
        """
    async def send_venue(self, /, chat_id: int, latitude: float, longitude: float, title: str, address: str, foursquare_id: str = "", foursquare_type: str = "", disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a venue — `messages.sendMedia` with an `inputMediaVenue`,
        Pyrogram's exact mapping (`provider` empty, the foursquare id/type
        riding the wire's `venue_id`/`venue_type`). Returns the sent message
        JSON (schema `message`), the venue media included.
        
        Same raw-wire policy as `send_message`: the send itself is a raw
        `messages.sendMedia`, so the reply envelope's peer lists are
        ingested and the message JSON is built from what the wire echoed.
        """
    async def send_video(self, /, chat_id: int, video: Any, caption: str = "", entities_json: str |None = None, has_spoiler: bool = False, ttl_seconds: int |None = None, duration: float = 0.0, width: int = 0, height: int = 0, thumb: Any |None = None, file_name: str |None = None, supports_streaming: bool = True, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a video. Returns the sent message JSON (schema `message`).
        """
    async def send_video_note(self, /, chat_id: int, video_note: Any, duration: int = 0, length: int = 1, thumb: Any |None = None, file_name: str |None = None, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a round video note — the document family's video-note tier,
        Pyrogram's exact mapping: the `round_message` video attribute with
        `duration` and `length` (the square side, both dimensions), a thumb
        when one is given, and no filename attribute. URLs are rejected the
        way Pyrogram's sender effectively does — its resolution order has
        no URL branch for video notes, so an HTTP(S) string reaches the
        file-id decoder and fails to decode. Video-note `file_id`s re-send
        statelessly. Returns the sent message JSON (schema `message`), the
        video-note media included.
        """
    async def send_voice(self, /, chat_id: int, voice: Any, caption: str = "", entities_json: str |None = None, duration: int = 0, disable_notification: bool = False, schedule_date: int |None = None, protect_content: bool = False, reply_to_message_id: int |None = None, reply_markup_json: str |None = None) -> str:
        """
        Send a voice note. Returns the sent message JSON (schema `message`).
        """
    async def sign_in_bot(self, /, token: str) -> str |None:
        """
        Sign in as a bot. Returns the bot user JSON, or None if already signed in.
        
        Kept on grammers' method: `auth.importBotAuthorization`'s lifecycle
        side-work (DC migration on 303, caching the self user into the
        session with `is_self`, seeding the update state) is the whole point
        of `bot_sign_in` — the wire reply (`auth.Authorization`) carries
        nothing beyond the user it already hands back.
        """
    async def sign_in_user(self, /, phone_number: str, phone_code_hash: str, phone_code: str) -> str:
        """
        Submit the login code — raw `auth.signIn`. Returns a JSON envelope:
        `{"status": "signed_in", "user": {…}}` on success,
        `{"status": "sign_up_required", "terms": {…}|null}` when the account
        does not exist yet (Pyrogram returns the `TermsOfService` or
        `False` for exactly this case). A 2FA-protected account raises the
        `SESSION_PASSWORD_NEEDED` RPC error — answer it with
        `check_password`.
        """
    async def sign_out(self, /) -> None:
        """
        Log out of the current account (raw `auth.logOut`); the session file
        is removed by the Python layer, like Pyrogram's `log_out`.
        """
    async def start_updates(self, /, catch_up: bool) -> None:
        """
        Begin pumping updates. `catch_up` also processes updates received while offline.
        
        Kept on grammers' `UpdateStream`: it is the update machinery itself
        (gap resolution, ordering, pts state) and it ingests every update's
        peer lists into the session on the way — nothing it receives is
        dropped before `next_update` sees it.
        """
    async def stop(self, /, updates_only: bool = False) -> None:
        """
        Cancel any in-flight `next_update`, sync update state, close connections.
        `updates_only` leaves the sender pool alive so in-flight handler calls
        (e.g. replies) can still complete while the dispatcher drains.
        """
    async def unban_chat_member(self, /, chat_id: int, user_id: int) -> None:
        """
        Unban a member (restore default permissions).
        
        The raw all-allowed `channels.editBanned` — "everything restored by
        default == unban" — with the reply's peers kept.
        """
    async def unpin_all_chat_messages(self, /, chat_id: int) -> None:
        """
        Unpin every message in a chat.
        """
    async def unpin_chat_message(self, /, chat_id: int, message_id: int = 0) -> None:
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
    Parse a Pyrogram command out of `text`.
    
    Mirrors `filters.command` exactly: `prefixes` and `commands` are tried in
    the given order; a command matches when the text starts with the prefix,
    then the command, then the bot `username` — with or without its `@`, or
    nothing — followed by whitespace or the end of the text. Arguments are
    then split honoring Pyrogram's quoting rules (quoted runs, escaped quotes
    and `\"` / `\'` unescaping).
    
    Returns `(command, args)` on a match — the *registered* command as
    iterated, not as typed — or `None` when nothing matches.
    """

def tl_schema() -> str:
    """
    The whole bundled TL schema (grammers' `tl/api.tl`, layer `LAYER`) as
    one JSON document — the raw-TL escape hatch's backbone. The
    Python layer builds its `raw` types from it: every constructor with
    its id, namespace, parameters (types and flag slots) and
    type-of/constructor-of category, exactly what serializing and
    deserializing raw objects needs.
    
    The parse happens once and is cached for the process lifetime.
    """
