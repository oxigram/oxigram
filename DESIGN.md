# Oxigram — End-to-End Design

> A drop-in replacement for **Pyrogram** whose MTProto engine is **grammers** (native Rust),
> exposed to Python through PyO3. The Python surface stays Pyrogram-shaped; the network layer
> underneath becomes a compiled native module.

**Status:** M1–M3 delivered (bot/user login incl. 2FA, updates, filters/handlers/plugins,
send/reply/edit/delete, the photo + document media tiers with upload/download,
the poll tier (`Client.send_poll` + the typed `Poll`), the Pyrogram parse-mode
dialect, the raw-TL escape hatch, session conversion,
reply-message resolution (`Message.reply_to_message` + `Client.get_messages`)).
**Target stack (pinned at PoC time):** grammers-client 0.10.0 · pyo3 0.29 · tokio 1 · maturin · Python 3.9+

---

## 0. Vision and motivation

Pyrogram is a well-loved Telegram MTProto client library for Python. The original project
stopped shipping releases after **2.0.106 (2023)**, and its entire MTProto stack (handshake,
encryption, serialization, update flow control) is pure Python asyncio code inherited from
Telethon. That code is CPU-heavy on hot paths, hard to maintain, and effectively frozen.

**Oxigram keeps what users love — the API, the filters, the handler model — and swaps the engine.**
[grammers](https://codeberg.org/Lonami/grammers) is an actively maintained, pure-Rust MTProto
implementation (0.10.0 released July 2026). Wrapping it for Python gives:

- **Performance**: crypto/serialization/TL-parsing compiled, no Python in the network loop.
- **Maintenance**: MTProto concerns live in a Rust project with CI and releases; Oxigram only
  maintains the *Python compatibility surface* and a thin binding.
- **Single dependency story**: one wheel containing a native `.so`, zero Python dependencies.
- **Compatibility**: bots written `from pyrogram import Client, filters` keep running.

### Goals

1. **Import compatibility** with typical Pyrogram 2.x bot code (client lifecycle, handlers,
   filters, `Message` bound methods, enums, error types).
2. **Native core**: all MTProto traffic (auth, RPC, update stream) executes in Rust on tokio.
3. **Pyrogram semantics fidelity** where they are observable to bot code: dispatcher groups,
   propagation exceptions, `command` parsing, `reply_text` quote-defaulting, marked chat IDs.
4. **A verifiable PoC**: a bot written *in Pyrogram style* runs end-to-end against
   Telegram's own servers, with the test suite exercising the real MTProto path.

### Non-goals (for the PoC; roadmap items instead)

- User (phone-number) login, 2FA — grammers supports it; the Python surface is not built yet.
- Media upload/download, inline keyboards, callback queries, polls (design covers, code deferred).
- Bot API (HTTP) emulation — out of scope; we speak MTProto only.
- Reading/writing Pyrogram's own `.session` files (migration is planned, see §9).

### Why grammers and not X

| Alternative | Why not chosen |
|---|---|
| TDLib bindings | Huge C++ binary, its own update model, no Pyrogram-like object model; the port would be a rewrite of *both* layers. |
| Fork/patch Pyrogram | Keeps the pure-Python MTProto engine and its maintenance burden. |
| Bot API library | Different API surface entirely; loses MTProto features (raw updates, user accounts, no bot-api server in the middle). |

grammers models the domain almost 1:1 with Pyrogram's mental model (peers/chats, messages,
updates), which makes the compat layer thin: it is a *translation* layer, not a re-architecture.

## 1. Layered architecture

The central insight: **Pyrogram's Python code is already the right shape.** The part worth
replacing is only its bottom layer (`pyrogram.session`/`connection`/`mtproto` — the network
engine). So Oxigram re-implements the *upper* layers in clean, dependency-free Python (mirroring
Pyrogram's public API), and replaces the bottom layer with a native Rust module.

```
┌─────────────────────────────────────────────────────────────────────┐
│  User bot code                                                      │
│  from pyrogram import Client, filters        ← unchanged imports    │
│  from pyrogram.types import Message                                  │
├─────────────────────────────────────────────────────────────────────┤
│  pyrogram  (shim package, pure Python re-exports of oxigram)        │
├─────────────────────────────────────────────────────────────────────┤
│  oxigram  (pure Python — the compat layer)                          │
│    client.py       Client: lifecycle, high-level methods, run()     │
│    dispatcher.py   groups, worker tasks, propagation semantics       │
│    filters.py      Filter algebra, command/regex/user/chat filters  │
│    handlers/       MessageHandler, EditedMessageHandler, Raw…       │
│    types/          Message, User, Chat (dict-built, bound methods)  │
│    enums.py        ParseMode, ChatType                              │
│    errors.py       RPCError, FloodWait, …                           │
├─────────────── ▲ JSON text, primitives only ▲ ──────────────────────┤
│  oxigram._oxigram  (Rust, PyO3)                                     │
│    runtime.rs    static multi-threaded tokio Runtime                │
│    client.rs     PyClient: bot_sign_in, send/edit/delete, next_upd… │
│    convert.rs    grammers types → schema JSON                       │
├─────────────────────────────────────────────────────────────────────┤
│  grammers-client 0.10                                               │
│    SenderPool/Runner (connections, DC migration)                   │
│    Client (invoke, peers, messages) · UpdateStream (gaps, pts)      │
│    SqliteSession (auth key + peer cache + update state)            │
├─────────────────────────────────────────────────────────────────────┤
│  Telegram (MTProto)                                                 │
└─────────────────────────────────────────────────────────────────────┘
```

### Module mapping (drop-in import table)

| Pyrogram import | Oxigram implementation |
|---|---|
| `pyrogram.Client` | `oxigram.client.Client` |
| `pyrogram.filters` | `oxigram.filters` |
| `pyrogram.handlers.MessageHandler` (+Edited/Raw) | `oxigram.handlers` |
| `pyrogram.types.Message/User/Chat` | `oxigram.types` |
| `pyrogram.enums.ParseMode/ChatType` | `oxigram.enums` |
| `pyrogram.errors` (`RPCError`, `FloodWait`, …) | `oxigram.errors` |
| `pyrogram.idle`, `StopPropagation`, `ContinuePropagation` | `oxigram` root |
| `pyrogram.raw.*` | `oxigram.raw` (M3 escape hatch: lazy classes from the bundled TL schema, `Client.invoke`) |

The `pyrogram` package shipped by the wheel is a thin shim (`from oxigram.client import *`-style
re-exports) so bots import it unchanged. Installing alongside real Pyrogram is unsupported
(one of them wins the import — documented).

### Threading/process model (M3: the coroutine bridge)

One process, three kinds of threads:

```
main thread            asyncio loop        handlers (Python coroutines)
   │                        ▲ await
   │   native.send_x(...) → pyo3 Coroutine ──┐
   │                        │                │ Handle::spawn(future)
   │                        │        ┌───────▼────────────────────┐
   │                        │        │ tokio runtime (shared)     │
   │                        │        │  SenderPoolRunner, timers, │
   │                        │        │  DC connections, RPC work  │
   │                        │        └───────┬────────────────────┘
   │                        ▲ await JoinHandle│
   └─ executor threads ─────┘ (only sync-callback filters / stop() remain)
```

- Python owns the event loop and all *policy*: dispatcher, filters, handlers, retries visible to
  users. Rust owns only *mechanics*: sockets, crypto, serialization, update gap resolution.
- Every native RPC method is an **async fn** (pyo3 `experimental-async`): awaiting it
  spawns the work onto the shared tokio runtime via `Handle::spawn` and awaits the
  `JoinHandle` — no executor thread per in-flight call, and the GIL is free while the
  future is pending. The bridge is invisible to the Python layer: its `_call` awaits
  whatever the method returns (coroutine or plain value).
- `next_update` is cancellation-safe: its spawned task selects against `stop()`'s oneshot,
  and a `StreamGuard` returns the update stream to its slot on every exit path — normal
  completion, `stop()`, or a dropped awaiter.
- `stop()` is prompt: `next_update` is wrapped in `tokio::select!` against a cancellation oneshot.

## 2. The boundary between Rust and Python

### 2.1 Why JSON text (for the PoC)

All native methods return **JSON-encoded strings** (or primitives). This is a deliberate
trade-off:

| Concern | JSON-text boundary | Direct `PyDict` building |
|---|---|---|
| pyo3 version stability | insensitive (only `String` crosses) | API churn risk (IntoPyObject, Bound) |
| Debuggability | trivial: log one line per update | needs pretty-printer |
| Testing | golden fixtures, byte-stable | object comparison |
| Future IPC ("daemon mode" core process) | free — schema is transport-agnostic | must be re-designed |
| Overhead | ~µs per update (parse) | none |

At bot workloads the parse cost is invisible next to network RTT; M3 may switch hot paths to
direct dict construction *behind the same schema* if measurements justify it.

### 2.2 Schema v1

The native layer stamps every envelope with `"v": 1` so wheel/core can evolve independently.

```jsonc
// user
{"v":1,"id":123,"is_bot":true,"first_name":"Echo","last_name":null,
 "username":"echo_bot","is_self":false,"dc_id":null}

// chat  (type: private|bot|group|supergroup|channel — pyrogram ChatType values)
{"v":1,"id":-1001234567890,"type":"supergroup","title":"My Group",
 "username":"mygroup","first_name":null,"last_name":null}

// photo  (the first media tier; the file ids are packed in the Bot API /
//         TDLib wire format by the core — see src/file_id.rs)
{"v":1,"file_id":"AgACAgIAA…","file_unique_id":"AgAD…","width":1280,"height":720,
 "file_size":8400,"date":1690000000,"ttl_seconds":null,"has_stickers":false,
 "thumbs":[{"v":1,"file_id":"AgACAgIAA…","file_unique_id":"AgAD…",
            "width":320,"height":180,"file_size":1200}]}

// poll  (its own media tier — MessageMediaPoll; Pyrogram's `Poll._parse`
//       fields, the layer-227 TextWithEntities shapes flattened to strings,
//       the option payload bytes b64-encoded like the voice waveform)
{"v":1,"id":"123456789","question":"Is this a poll question?",
 "options":[{"text":"Yes","voter_count":3,"data":"AA"},
            {"text":"Maybe","voter_count":2,"data":"AQ"}],
 "total_voter_count":5,"is_closed":false,"is_anonymous":true,"type":"regular",
 "allows_multiple_answers":true,"chosen_option_id":1,"correct_option_id":null,
 "explanation":null,"explanation_entities":null,"open_period":300,"close_date":null}

// message  (the media kinds are typed objects; every kind key below is
//         present, null unless it is the classified kind)
{"v":1,"id":42,"text":"hi","caption":null,"date":1690000000,"outgoing":false,
 "service":false,"empty":false,"chat":{…},"from_user":{…},"sender_chat":null,
 "reply_to_message_id":null,"media":"video","photo":null,
 "video":{"file_id":"BAACAgIAAx…","file_unique_id":"AgAD…","file_name":"clip.mp4",
          "mime_type":"video/mp4","file_size":4200,"date":1690000000,
          "duration":61,"width":1280,"height":720,"supports_streaming":true,
          "ttl_seconds":null,"thumbs":[…]},
 "audio":null,"voice":null,"animation":null,"document":null,"sticker":null,
 "video_note":null,"poll":null,"has_media_spoiler":false,
 "entities":[{"type":"bold","offset":0,"length":4}]}

// update envelope  (type: new_message|edited_message|callback_query|inline_query|raw)
{"v":1,"type":"new_message","message":{…}}
```

Field mapping (grammers 0.10 → schema → Pyrogram type):

| grammers | schema | pyrogram |
|---|---|---|
| `Message::id()` | `id` | `Message.id` |
| `Message::text()` ("" if none) | `text` (None if empty/service), `caption` if media | `Message.text` / `.caption` |
| `Message::date()` | `date` (unix) | `Message.date` |
| `Message::outgoing()` | `outgoing` | `Message.outgoing` / `.incoming` |
| `Message::action()` Some | `service` | `Message.service` |
| `Message::peer()` | `chat` | `Message.chat` |
| `Message::sender()` (User) | `from_user` | `Message.from_user` |
| `Message::sender()` (Channel) | `sender_chat` | `Message.sender_chat` |
| `Message::reply_to_message_id()` | `reply_to_message_id` | `Message.reply_to_message_id` |
| `Message::media()` Some | `media` (bool stub; `"photo"` for the photo tier) | `Message.media` |
| `Message::photo()` Some | `photo` (+ `media:"photo"`) | `Message.photo` / `MessageMediaType.PHOTO` |
| `MessageMediaPoll` | `poll` (+ `media:"poll"`) | `Message.poll` / `MessageMediaType.POLL` |
| `Peer::id().bot_api_dialog_id()` | chat/user `id` | marked IDs (see §3) |
| `Peer::name()`/`title()`/`username()` | chat fields | `Chat.title` / `.username` / `.first_name` |
| `User::is_bot()`/`first_name()`/… | user fields | `User.is_bot` / `.first_name` / … |
| `User::photo()` (avatar) | user `dc_id` (the photo's datacenter; `null` without photo) | `User.dc_id` |

The `photo` object mirrors Pyrogram's `Photo._parse`: the largest size's
dimensions (`PhotoSizeProgressive` counts at its biggest part), its packed
`file_id` (the photo-size source rides inside it, so thumbnails get their
own), and one `Thumbnail` per plain size below the largest. The packing is
the TDLib/Bot API format — binary record, zero-RLE, URL-safe base64,
`[30, 4]` version trailer — reimplemented in `src/file_id.rs` and pinned by
golden vectors; decoding it back yields the `(id, access hash, file
reference)` a `send_photo(file_id=…)` needs, so re-sending is stateless
exactly like Pyrogram's `get_input_media_from_file_id`.

`empty` is stamped only on the `messageEmpty` answers id lookups return for
deleted messages (Pyrogram's `Message.empty`). Reply resolution itself is
*not* a wire field: like Pyrogram, the schema carries only
`reply_to_message_id`, and the Python layer's `Message._parse` expands the
reply (§4.3) — cache-first, then one `get_messages` fetch with the
replying message's own id (`InputMessageReplyTo`).

Only `NewMessage` and `MessageEdited` are normalized into friendly envelopes. Everything else
from grammers' `Update` enum arrives as `{"type":"raw"}` and is passed to `RawUpdateHandler`
subscribers only.

### 2.3 Native surface (`oxigram._oxigram.PyClient`)

All methods are **blocking**, GIL-released, and safe to call from any thread.

| Method | Signature | Notes |
|---|---|---|
| `PyClient(api_id, api_hash, session_path)` | ctor | opens sqlite session, starts pool runner on tokio |
| `is_authorized()` | → `bool` | cheap (GetState 401 probe) |
| `sign_in_bot(token)` | → user JSON | no-op-safe if already authorized; caches `me` + peers |
| `send_code(phone)` | → sent-code JSON | raw `auth.sendCode` (classic phone flow) with the 303 migration |
| `sign_in_user(phone, hash, code)` | → status JSON | raw `auth.signIn`; `signed_in` user, `sign_up_required` terms, 2FA raises `SESSION_PASSWORD_NEEDED` |
| `check_password(password)` | → user JSON | grammers' SRP `auth.checkPassword` on fresh `account.getPassword` |
| `get_password_hint()` | → `str?` | `account.getPassword().hint` |
| `sign_out()` | — | raw `auth.logOut` (the Python layer removes the session file) |
| `start_updates(catch_up)` | — | builds grammers `UpdateStream` from the pool receiver |
| `next_update()` | → **dict** or `None` | the direct-dict hot path: schema v1 as Python objects; `None` = stopped; cancellable by `stop()` |
| `get_me()` | → user JSON | cached after sign-in |
| `get_messages(chat_id, message_ids, reply_to_message_ids)` | → message JSON array | the id-lookup primitive of Pyrogram's `get_messages`: raw `messages.getMessages` (private chats + basic groups share one account-global id sequence, no peer needed) / `channels.getMessages` (supergroups/channels number per channel); `InputMessageID` vs `InputMessageReplyTo` ids — the latter fetches *the message those ids reply to*, which is how `Message.reply_to_message` resolves; `replies` chaining lives in the Python layer |
| `send_message(chat_id, text, parse_mode, reply_to_id, link_preview, reply_markup_json, entities_json)` | → message JSON | parse_mode: `"markdown"\|"html"\|"none"`; `entities_json` (the dialect parser's output) overrides it |
| `send_photo(chat_id, photo, file_name, caption, parse_mode, has_spoiler, ttl_seconds, disable_notification, reply_to_id, reply_markup_json, entities_json)` | → message JSON | `photo` is a local path, bytes, an HTTP(S) URL or a photo `file_id`; `entities_json` as above |
| `send_document(chat_id, document, thumb, file_name, caption, parse_mode, entities_json, force_document, …)` | → message JSON | the document family: `force_file` only on path uploads (Pyrogram's quirk) |
| `send_video(chat_id, video, caption, parse_mode, entities_json, has_spoiler, ttl_seconds, duration, width, height, thumb, file_name, supports_streaming, …)` | → message JSON | `DocumentAttributeVideo` + filename, Pyrogram's attribute set |
| `send_audio(…, duration, performer, title, thumb, file_name, …)` | → message JSON | `DocumentAttributeAudio` (voice unset) + filename |
| `send_voice(…, duration, …)` | → message JSON | `DocumentAttributeAudio(voice=true)`, no filename attribute |
| `send_animation(…, unsave, has_spoiler, duration, width, height, thumb, file_name, …)` | → message JSON | Video+Filename+**Animated** (Pyrogram's order); `unsave` posts `messages.saveGif` |
| `send_poll(chat_id, question, options_json, is_anonymous, quiz, allows_multiple_answers, correct_option_id, solution, solution_entities_json, open_period, close_date, is_closed, disable_notification, reply_to_id, reply_markup_json)` | → message JSON | `messages.sendMedia` with `InputMediaPoll` — no upload path; Pyrogram's flag mapping (`is_anonymous` → `public_voters` inverted, `correct_option_id` → `Vector<int>`, `open_period` → `close_period`), layer-227 `TextWithEntities` questions/answers built with empty entities, the explanation's entity list via the same `entities_json` bridge; option counts/lengths are Telegram's to judge (`POLL_OPTIONS_INVALID` & friends surface mapped) |
| `download_media(file_id, file_path?)` | → `str` path or `bytes` | grammers' streaming iterator (DC migration, concurrent big files) |
| `download_chunk(file_id, chunk_offset, chunk_size)` | → `bytes` | one 4–512 KiB chunk — `Client.get_file`'s generator |
| `edit_message_text(chat_id, message_id, text, parse_mode, link_preview, reply_markup_json, entities_json)` | → message JSON | raw `messages.editMessage`; the reply's `updateEditMessage` carries the edited message |
| `delete_messages(chat_id, message_ids)` | → `int` | count deleted |
| `resolve_username(username)` | → chat JSON or `None` | caches PeerRef |
| `resolve_peer(chat_id)` | → InputPeer JSON | Pyrogram's `resolve_peer`: the peer kind, bare id and access hash the raw layer needs to build `InputPeerUser`/`InputPeerChat`/`InputPeerChannel`; cache-first, `PEER_ID_INVALID` on a miss |
| `raw_invoke(request_bytes)` | → `(id, bytes)` | the M3 escape hatch: a pre-serialized function (constructor id + params) on the home DC, response verbatim |
| `stop(updates_only)` | — | cancels `next_update`, syncs update state, quits pool |

Plus module-level functions and constants: `parse_command` (the command-parsing
hot path used by `filters.command`, §4.2 — pure, no client state, pinned by the
shared golden corpus `tests/parse_command.jsonl`),
`build_session` (Pyrogram session conversion, §9), `tl_schema` (the bundled
api.tl + mtproto.tl schemas as one JSON document — the raw escape hatch's
backbone, §9 M3), `CORE_VERSION`, schema `v`, `LAYER`.
Rust-side exceptions: `RPCError` (with `code`, `name`, `value`) and `OxigramError`
for bridge/config faults.

**Raw-wire policy.** Every client method talks to Telegram through raw
`tl::functions` invokes instead of grammers' high-level convenience methods
(only `bot_sign_in`/`is_authorized`/the `UpdateStream`/`upload_stream` stay —
they do session lifecycle or pure transport work whose replies carry nothing
schema-visible; `upload_stream` is the multipart machinery — chunking, md5,
parallel big-file parts — and its replies are bare bools). Two reasons:

- grammers' convenience layer summarizes replies (e.g. `set_banned_rights`
  `.map(drop)`s the `Updates` echo, `send_message` reduces the envelope to a
  `Message`), so raw responses that carried peer lists and extra fields were
  lost before the converter ever saw them;
- keeping the raw envelope means nothing the wire returns is dropped: the
  peer lists riding along every reply are ingested (persisted to the session
  like grammers' `build_peer_map`, plus the metadata/ref caches), and the
  message JSON is built straight from the echo (`sent_message_json` /
  `edited_message_json`), including the private-send `updateShortSentMessage`
  path.

The side-jobs the high-level methods used to perform are replicated
explicitly: `cache_peer` persistence, mention-name entity resolution
(`tg://user?id=` links need the session's access hash), `random_id` generation,
and peer resolution (`users.getUsers`/`messages.getChats`/`channels.getChannels`).

## 3. Identity: chat IDs and peer resolution

Pyrogram code uses **marked ("Bot API") IDs**: users positive (`123`), basic groups negated
(`-123`), supergroups/channels `-100…-prefixed` (`-1001234…`). Bot code compares
`message.chat.id` against literals of this shape, so Oxigram must speak the same dialect —
grammers conveniently does: `PeerId::bot_api_dialog_id()` / `PeerId::from_bot_api_dialog_id()`
implement exactly this convention (verified against Pyrogram's `utils.get_peer_id`:
`MAX_CHANNEL_ID - channel_id == -1000000000000 - channel_id`).

To *send* to a peer, MTProto needs its **access hash** — grammers models this as a `PeerRef
{id, auth}`. The Rust core keeps a process-lifetime cache:

```
cache: Mutex<HashMap<i64 /* marked id */, PeerRef>>
```

- filled from: every received message (`Message::peer_ref()` / `sender_ref()`), `get_me`,
  `resolve_username`, and send results;
- on miss: `PeerId::from_bot_api_dialog_id(id).to_ambient_ref()` → `Client::resolve_peer()`
  (RPC that self-heals the cache; works for peers the bot is entitled to see);
- `chat_id="me"` / `"self"` and `@username` strings are resolved at the Python layer first
  (`"me"` → `client.me`, `@user` → native `resolve_username`) — matching Pyrogram's
  `resolve_peer` contract for strings;
- `Client.resolve_peer(peer_id)` — Pyrogram's advanced method — is the public form:
  it maps `"me"`/`"self"` to `raw.types.InputPeerSelf`, digit strings to `PeerIdInvalid`
  (phone lookups need a session storage oxigram does not keep), and everything else
  to the `InputPeerUser`/`InputPeerChat`/`InputPeerChannel` object built from the
  native payload — ready to pass into any raw `invoke` call.

Sessions: grammers `SqliteSession` (sqlite file) stores the auth key, DC list, **peer cache**
and update-state — this is also what lets grammers resolve update gaps correctly. File name:
`{name}.oxigram.session` (never `{name}.session`, to avoid colliding with real Pyrogram files).
It persists on write; no explicit save step.

## 4. Compatibility semantics — the fidelity contract

These are the behaviors bot code can *observe*; each is implemented to match Pyrogram 2.0.106
(checked against its source, not guessed):

### 4.1 Dispatcher

- Handler **groups** (`group=0` default), iterated in ascending group order; within a group,
  handlers in registration order.
- First handler whose filters pass **handles the update and ends that group** (later handlers in
  the same group are skipped for that update); next group still gets it.
- `message.continue_propagation()` → `ContinuePropagation`: skip remaining handlers **in the same
  group** (next group still runs).
- `message.stop_propagation()` → `StopPropagation`: drop the update entirely.
- An exception in a handler is logged and **ends that group** (same as a normal return).
- `RawUpdateHandler` fires for every update, before typed handlers would (same first-match-wins
  ordering), receiving the raw envelope dict.
- Updates are consumed by `workers` async worker tasks pulling from a queue
  (Pyrogram default: `min(32, cpu+4)`; same default here, configurable via `workers=`).

### 4.2 Filters

- `Filter` objects with async `__call__(client, update)` and `&` / `|` / `~` algebra
  (`AndFilter` short-circuits left-to-right, `OrFilter` short-circuits on first `True`).
- `filters.command(...)` **sets `message.command`** to `[command, *args]` on match, with
  the exact same argument-quoting rules as Pyrogram (`(["'])(.*?)(?<!\\)\1|(\S+)`
  semantics: quoted runs, escaped quotes, `\"`/`\'` unescaping), optional
  `@botusername` suffixing, case-insensitivity by default, and
  `prefixes=None/""` meaning "no prefix". The parsing runs in the native core
  (`_oxigram.parse_command`) as a per-message hot path, pinned by a shared
  golden corpus (`tests/parse_command.jsonl`, run by both `cargo test` and
  pytest). One deliberate divergence: commands are matched
  literally — Pyrogram splices the command into a regex, so names containing
  regex metacharacters raise `re.error` there and match literally here.
- `filters.regex(...)` sets `update.matches` to the list of `re.Match` objects.
- `filters.user(...)` / `filters.chat(...)` are set-backed and accept ids or usernames
  (plus `"me"`/`"self"`).
- `filters.private` ≡ chat type ∈ {PRIVATE, BOT}; `filters.group` ≡ {GROUP, SUPERGROUP};
  `filters.channel` ≡ {CHANNEL}; `text`, `caption`, `reply`, `forwarded`, `service`, `media`,
  `me`, `bot`, `incoming`, `outgoing`, `mentioned`, `via_bot` follow Pyrogram truthiness rules.
- `filters.photo` matches the photo media tier (`Message.photo`); the other media-kind
  filters (`video`, `audio`, …) stay truthiness stubs until their tiers land.
- `filters.create(func)` for custom filters.

### 4.3 `Message` bound methods

- `Message._parse` is Pyrogram's update/send entry point, `replies=1`
  semantics included: a reply header resolves to `reply_to_message` —
  from the client's `message_cache` (a 10000-entry FIFO, Pyrogram's) when
  the message was seen before, otherwise one `get_messages` fetch passing
  the *replying* message's own id (Telegram's `InputMessageReplyTo`, the
  Bot API's server-side `reply_to_message` done client-side). The reply is
  never expanded further; a vanished reply (`MESSAGE_IDS_EMPTY`) stays
  `None`; service and empty messages are neither expanded nor cached.
  Updates (dispatcher), sent messages and edits all parse through it, so
  `reply_to_message` is available wherever Pyrogram has it.
- `Client.get_messages(chat_id, message_ids=…, reply_to_message_ids=…,
  replies=1)` — Pyrogram's method on both ends: single id → one Message
  (`empty=True` for deleted), iterable → list, `reply_to_message_ids`
  fetches what those ids reply to, `replies=0/-1` skip/follow the chain;
  the reply fetch is batched per level like `utils.parse_messages`.
- `reply_text(text, quote=None, …)` with Pyrogram's default: **quote=False in private chats,
  True otherwise**; `reply` is an alias of `reply_text` (verified against 2.0.106 — it has no
  separate `respond`/`answer`).
- `reply_photo(photo, quote=None, caption="", …)` — same quote defaulting, `photo` accepts
  the same four input kinds as `Client.send_photo`.
- `reply_document` / `reply_video` / `reply_audio` / `reply_voice` / `reply_animation` —
  the document-family bound methods, same quote defaulting, same inputs as their
  `Client.send_*` counterparts.
- `download(file_name="", in_memory=False, …)` — bound shortcut for
  `Client.download_media(self, …)` (a path, or a `BytesIO` in memory).
- `edit_text(text, ...)` (alias `edit`), `delete(revoke=True)`.
- `Message.text` is `None` for service and empty messages; media captions go to `.caption`
  (grammers reports caption via `text()`; the converter re-routes when `media()` is set).
- `Message.media` is the `MessageMediaType` enum for every parsed kind (photo and the
  document family) and `True` for other media; the per-kind field (`Message.video`,
  `.audio`, `.voice`, `.animation`, `.document`, `.sticker`, `.video_note`) carries the
  typed object with its Bot API-compatible `file_id` (§2.2).
- `Message.entities` / `.caption_entities` carry the wire's entity list as
  `MessageEntity` objects (offsets in UTF-16 code units), routed like text/caption.

### 4.4 Client lifecycle

- `Client(name, api_id=…, api_hash=…, bot_token=…, workers=…, workdir=…, parse_mode=…)` — a
  strict-subset signature; unknown Pyrogram kwargs are accepted-and-ignored with a warning where
  they have no native effect yet (`proxy`, `test_mode`, …), so existing bots don't crash.
- `start()` authorizes (bot token from ctor or `start(bot_token=…)`), fetches+caches `me`,
  starts update pumping; `stop()` cancels, syncs update state, quits the pool.
- `run()` ≡ `start()` + `idle()` + `stop()`; `run(coro)` runs just that coroutine (Pyrogram
  semantics). `idle()` blocks until SIGINT/SIGTERM/SIGABRT (asyncio signal handlers + sleep loop).
- `async with Client(...) as app` context manager; `get_me()` cached into `app.me`;
  `set_parse_mode()` honored.

### 4.5 Parse modes

**M2 conformance: the Pyrogram 2.0.106 dialect is ported into the Python layer**
(`oxigram/parser.py`, clean-room) and its output is byte-identical — pinned by
`tests/parse_mode_corpus.json`, 45 cases generated by running real Pyrogram's
own parser (the same detour `tests/parse_command.jsonl` takes for commands).
`DEFAULT` parses the *combined* Markdown+HTML dialect (`**bold**`, `__italic__`,
`--underline--`, `~~strike~~`, `||spoiler||`, `` `code` ``, ``` ```pre```
(with the whole first line as the language), `[text](url)`; unknown HTML tags
stripped, unclosed tags dropped, no backslash escapes); `MARKDOWN` is strict
Markdown (user HTML escaped first); `HTML` parses Pyrogram's tag set
(`b/strong/i/em/u/s/del/strike/blockquote/code/pre/a/spoiler`, `tg://user?id=`
mentions, the double-unescape quirk); `DISABLED` is plain text. Offsets are
UTF-16 code units. An explicit `entities=` list overrides the parse mode —
the text is used verbatim, exactly Pyrogram's contract.

The parser runs client-side and ships the entity list to the core as
`entities_json` (a typed parameter of every send path); `text_mention`
entities are bound to the session's access hash natively, like the parsed
mention-name entities.

### 4.6 Errors

grammers `InvocationError::Rpc(RpcError { code, name, value })` → Python `RPCError` subclass:
message text follows Pyrogram's `Telegram says: [420 FLOOD_WAIT_X] - …` shape, `FloodWait`
carries `.value` seconds (auto-raised as the mapped class where one exists). PoC ships
`RPCError`, `UnknownError`, `FloodWait`; the full ~500-class table is code-generated from
grammers' TL error list in M2.

## 5. Rust core design

Crate layout (PoC: one crate; target split shown for post-PoC):

```
src/
  lib.rs       #[pymodule] _oxigram, declarative form (introspectable:
               maturin generate-stubs); exception types; version consts;
               tl_schema (the bundled TL schemas as JSON)
  runtime.rs   static tokio Runtime (multi-thread, lazily init'd OnceLock)
  client/      the PyClient surface — one file per pymethod:
    mod.rs       the #[pyclass] struct (state) + module wiring
    bridge.rs    the JSON error payloads crossing the Python boundary
    peers.rs     peer resolution/ingestion, the ref + full-peer caches
    messaging.rs send-path helpers (markup, random ids, entities, parse
                 modes, the short-sent chat patch)
    media.rs     the media tiers (uploads, MediaKind attributes, the
                 shared sendMedia core + send_document_family)
    downloads.rs packed file_id → raw download locations
    admin.rs     the ban/restrict/promote rights builders
    auth.rs      user-login completion helpers
    updates.rs   the StreamGuard + stream-slot helpers
    methods/     one file per #[pymethods] method (40 files, each
                 `use super::*` + a single-method impl block — pyo3's
                 `multiple-pymethods` collects them via inventory; the
                 shared import surface lives in methods/mod.rs)
  convert.rs   pure fns: grammers types → serde_json::Value (unit-testable),
               the document media tier, entities, the direct-dict materializer
  command.rs   pure fns: Pyrogram command parsing (unit-testable; golden
               corpus shared with the pytest suite)
  file_id.rs   pure fns: the Bot API / TDLib file_id wire format (pack/unpack
               photos *and* the document family; golden-vector-pinned against
               real Pyrogram output, unit-testable)
  migration.rs Pyrogram → oxigram session writing via the Session trait
  tl/          the vendored grammers schemas (api.tl, mtproto.tl — the layer
               `raw.all.layer` reports)

target layout (M2+):
  oxigram-core   # no pyo3; grammers orchestration, JSON out — reusable by CLI/daemon
  oxigram-py    # thin PyO3 binding over oxigram-core
```

Key mechanics:

- **Runtime**: one global `tokio::Runtime` (multi-thread), created lazily on first client.
  The `SenderPoolRunner` is spawned onto it; every Python-originated RPC call
  `runtime().handle().spawn(future)`s its work and awaits the `JoinHandle`
  (the M3 coroutine bridge — see §1).
- **GIL discipline**: no Rust future holds Python objects across an await; results are
  `serde_json::Value` → JSON strings (or dicts, on the update hot path) materialized
  while attached. No Rust→Python callbacks at all (Python pulls updates; Rust never
  pushes) — this removes an entire class of deadlock/lifecycle bugs and keeps the core
  usable from a non-Python host later.
- **Cancellation**: each `next_update` registers a oneshot sender under a mutex with the
  `stopped` flag checked under the same lock (no lost-wakeup race); `stop()` fires it, syncs
  update state, `handle.quit()`s the pool. A `StreamGuard` returns the update stream to its
  slot on *every* exit path — including a Python-side cancellation dropping the awaiter.
- **Errors**: `PyErr` built from `InvocationError` (`Rpc` → `RPCError{code,name,value}`;
  `Dropped`/`Io`/`Transport` → `OxigramError` with context). `serde_json`/session open faults
  are bridge errors.

### Update pipeline (end to end)

```
telegram ─MTProto→ SenderPoolRunner ─UpdatesLike→ UpdateStream (gap resolution, ordering)
  → PyClient::next_update ─convert.rs→ schema v1 envelope, as a dict (direct-dict hot path)
  → asyncio.Queue (no parsing step)
  → dispatcher worker tasks → filter algebra → handler coroutine → bound methods
       → e.g. Message.reply_video → Client.send_video → native coroutine
       → Handle::spawn → grammers upload_stream + sendMedia → MTProto → Telegram
```

## 6. Python layer layout

```
python/oxigram/
  __init__.py     Client, idle, Parser, StopPropagation, ContinuePropagation, __version__
  bridge.py       native module loader (the compiled Rust extension)
  client/        the Client, assembled one file per method:
    __init__.py    class Client(ClientBase) — the method assignments,
                   the hybrid on_* decorators, the async context manager
    base.py        ClientBase: the constructor, the native-call bridge,
                   parse-mode helpers, chat-id resolution, handler
                   registry (+ the module-level idle/ainput/random_id)
    decorators.py  the hybrid on_* decorators' machinery
    methods/       one file per method — a plain function whose `self`
                   is annotated `Client` (plus `_inputs.py`, the media
                   argument normalizers the document senders share)
  dispatcher.py   Dispatcher + worker tasks (pyrogram semantics, §4.1)
  filters.py      Filter algebra + built-ins (§4.2)
  parser.py       the Pyrogram 2.0.106 parse-mode dialect (M2 conformance)
  raw/            the raw-TL escape hatch: core (serializer/deserializer,
                  dynamic classes) + lazy (installable module trees)
  handlers/       Handler, MessageHandler, EditedMessageHandler, RawUpdateHandler
  types/          Message (bound methods), User, Chat, Photo, the document
                  family (Video/Audio/Voice/Animation/Document/Sticker/
                  VideoNote), Poll/PollOption, MessageEntity, SentCode —
                  constructed from schema dicts
  enums.py        ParseMode, ChatType, MessageMediaType, … (pyrogram values
                  via AutoName-style str enum)
  errors.py       RPCError family
python/pyrogram/  the drop-in shim (re-exports oxigram symbols under pyrogram paths,
                  raw included)
python/hydrogram/ the Hydrogram-shaped shim (its raw stubs are the real escape hatch now)
```

Design rules for the layer:

- **Zero dependencies**, stdlib only (asyncio, json, re, signal, enum, logging).
- Types are plain classes built from boundary dicts (not dataclasses, to allow the pyrogram
  attribute-of-None contract: absent fields become `None` attributes).
- `Message` carries its `_client` reference for bound methods (pyrogram does the same).
- The `pyrogram` shim is generated as re-export modules so `from pyrogram.types import Message`
  yields *the same class object* as `oxigram.types.Message` (is-comparison safe).

## 7. Packaging and distribution

- **maturin** backend; `python-source = "python"` ships **both** `oxigram` and the `pyrogram`
  shim (plus `hydrogram`) from one wheel; `module-name = "oxigram._oxigram"` places the
  extension inside the package (no top-level namespace pollution beyond the three packages).
- Dev loop: `maturin develop` into a venv; `pytest` for the pure-Python suite; `cargo test`
  for converter/schema tests.
- Release: wheels for the usual matrix; abi3 (cp39+) once pyo3 features allow — the Rust deps
  (tokio, libsql) have no Python coupling. sdist for source builds.
- **Licensing**: oxigram code is dual MIT/Apache-2.0 (same as grammers/pyo3/tokio). Pyrogram
  itself is LGPL-3; Oxigram is a clean-room re-implementation of an *API* (names, signatures,
  behavior), with no Pyrogram code, docstrings, or comments copied — APIs and behavior are not
  copyrightable expression. The optional `pyrogram` shim must therefore not vendor Pyrogram's
  files; it contains only original re-export code. (Not legal advice; see NOTICE.)

## 8. Testing strategy

| Layer | How | What |
|---|---|---|
| Rust converters | `cargo test` | schema golden JSON (user/chat/message/envelope), marked-ID math, the document media tier, the poll tier, entities |
| File ids | `cargo test` | golden vectors computed by running real Pyrogram 2.0.106 (`FileId.encode`): photos, thumbs, every document kind, the empty-reference trailer quirk |
| Command parsing | `cargo test` + pytest, shared corpus | `tests/parse_command.jsonl`: quoting, escapes, `@bot` suffixes, prefixes, case — the real native core must agree with Pyrogram 2.0.106 |
| Parse modes | pytest, golden corpus | `tests/parse_mode_corpus.json`: 45 cases generated by running real Pyrogram's parser — the dialect is byte-identical (text, entities, UTF-16 offsets) |
| Raw TL | pytest | serializer golden bytes (ping, flags, vectors), round-trips, lazy class tree, the three shims, unknown-constructor placeholders |
| Python filters | pytest | regex, algebra short-circuit, set filters, the media kinds |
| Python dispatcher | pytest | group ordering, first-match-wins, Continue/StopPropagation, worker stop semantics |
| Types & bound methods | pytest | quote defaulting, text/caption routing, media-tier fields, entities routing, propagation methods |
| Client surface | pytest (mock native) | argument marshaling of the sends, download naming, auth-flow mapping, the coroutine-bridge `_call` |
| **Full stack, live** | pytest `tests/test_live_telegram.py`, real api_id/hash/token | sign-in, `get_me`, send/edit/delete round-trips, the document family, polls (regular + quiz), downloads (disk/memory/streaming), parse-mode entities on the wire, raw `invoke` — against Telegram's own servers; skipped without credentials |
| Full stack, manual | `examples/echo_test.py`, real credentials | long-running smoke bot with verbose logging |
| Conformance corpus | record/replay | same bot run against pyrogram and oxigram, comparing outbound requests |

MTProto behavior is verified against Telegram's production servers, so what
the tests pass is what users see.

## 9. Roadmap

- **M1 — PoC (this repo)**: bot login, new/edited message updates, dispatcher+filters+handlers,
  send/reply/edit/delete/get_me/resolve, `pyrogram` shim, live-verified examples, tests.
- **M2 — daily-driver bots**: ~~media send/receive + streaming upload/download~~ ✅ *delivered:
  the full document tier — `send_document` / `send_video` / `send_audio` / `send_voice` /
  `send_animation` (all four Pyrogram input kinds, thumbs, the exact per-method attribute
  sets incl. `send_animation`'s `unsave` saveGif), the typed objects (`Video`, `Audio`,
  `Voice`, `Animation`, `Document`, `Sticker`, `VideoNote`) with Bot API-compatible
  `file_id`s in the document-family wire format (`src/file_id.rs`, golden-pinned against
  real Pyrogram output incl. its empty-reference trailer quirk), `download_media`
  (disk + in-memory, grammers' streaming iterator underneath), `Client.get_file` /
  `Message.download`, and the media-kind filters —*,
  ~~parse-mode conformance~~ ✅ *delivered: the Pyrogram 2.0.106 markdown/HTML dialect
  ported into the Python layer (`oxigram/parser.py`, clean-room, byte-identical output
  pinned by `tests/parse_mode_corpus.json` — 45 cases generated by running real
  Pyrogram's parser; DEFAULT parses combined Markdown+HTML, MARKDOWN is strict,
  `entities=` overrides both, offsets in UTF-16 code units)*, ~~more filters~~ ✅ *the
  media-kind filters (`video`, `audio`, `voice`, `animation`, `document`, `sticker`,
  `video_note`) are real now that their tiers land*.
  ~~callback queries, inline mode, full error-class table, plugin system~~ ✅ *delivered:
  callback queries (+`answer_callback_query`), inline queries (+`answer_inline_query`
  with article results), inline keyboards on send/edit, the plugin system
  (`plugins=` loader + class-level `@Client.on_*` decorators), the RPC error
  hierarchy (code families + named errors), chat administration (member/ban/restrict/
  promote/pin), bound `Chat` methods, `User.language_code`/`mention`, `Message.json`,
  and a second import shim: `python/hydrogram` (EduuRobot runs on it live, 115
  handlers).*
- **M3 — parity & performance**: ~~user login (+2FA)~~ ✅ *delivered: `Client.send_code` /
  `sign_in` / `check_password` (Pyrogram 2.0.106's `check_password` name) /
  `log_out` / `get_password_hint` + the interactive `authorize()` console flow
  (phone, code, hidden 2FA password; raw `auth.sendCode`/`signIn` with the 303
  DC migration, grammers' SRP `check_password`), `SessionPasswordNeeded` /
  `PHONE_CODE_*` / `PASSWORD_HASH_INVALID` mapped to their Pyrogram classes,
  sign-up-required returning the `TermsOfService`*, ~~Pyrogram `.session` **migration
  tool**~~ ✅ *delivered in the PoC — `python -m oxigram.convert` (validated live: a real
  Pyrogram 2.0.106 bot session converted and reused by oxigram with no re-login; also
  unlocks user-account sessions via conversion)*, ~~pyo3 coroutine bridge (no
  thread-per-call)~~ ✅ *delivered: every native RPC method is now a pyo3 coroutine
  (`experimental-async`) that spawns onto the shared tokio runtime and awaits the
  `JoinHandle` — zero executor threads per in-flight call, true cancellation via
  the `next_update` stream guard; the Python layer's `_call` awaits them
  directly*, ~~direct-dict hot path behind schema v1~~ ✅ *delivered: `next_update`
  hands the schema v1 envelope over as a dict built straight from the converter's
  tree (no serialize/parse round trip); every cold path stays JSON text so a
  future daemon-mode core can serve both*, ~~`pyrogram.raw` escape hatch via
  grammers `tl`~~ ✅ *delivered: the bundled api.tl + mtproto.tl schemas (layer 227)
  are dumped as JSON (`_oxigram.tl_schema`), and `oxigram.raw` /
  `pyrogram.raw` / `hydrogram.raw` generate every constructor lazily from it
  (byte-exact TL serializer/deserializer — flags, vectors, bare types, generic
  slots; unknown constructors become placeholders instead of errors);
  `Client.invoke(obj)` sends any raw function through the byte-level wire
  channel, and `Client.resolve_peer(peer_id)` maps any peer id (marked int,
  @username, "me") to its raw InputPeer — Pyrogram's advanced method,
  cache-first against the core's peer cache*, ~~`message.reply_to_message`~~ ✅ *delivered:
  the update, send and edit paths all resolve reply headers into
  `reply_to_message` (Pyrogram's `Message._parse` `replies=1` semantics —
  the client's `message_cache` first, then the native
  `get_messages`/`InputMessageReplyTo` fetch), the full
  `Client.get_messages` (`message_ids` / `reply_to_message_ids` /
  `replies` chaining, batched like `utils.parse_messages`), and deleted
  messages parse with Pyrogram's `Message.empty` flag*, ~~polls~~ ✅ *delivered:
  `Client.send_poll` / `Message.reply_poll` (regular + quiz, anonymous/public
  voters, `correct_option_id` + the parsed explanation, `open_period` /
  `close_date`) and the typed `Poll`/`PollOption` riding `Message.poll` on
  sends, id lookups and incoming updates alike — the layer-227 wire shapes
  flattened to Pyrogram's (`TextWithEntities` questions/answers, `Vector<int>`
  correct answers), Pyrogram's poll-message cache skip included
  (`UpdateMessagePoll` vote updates / `PollHandler` remain deferred)*.
- **M4 — ecosystem**: abi3 wheels + CI matrix, docs site, `oxigram daemon` (out-of-process core
  serving multiple language bindings over the same JSON schema), type stubs ✅ *partially
  delivered: the native module ships `_oxigram.pyi`, auto-generated from pyo3's
  `experimental-inspect` introspection via `maturin develop --generate-stubs`*.

## 10. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| grammers is pre-1.0; API churn (0.7→0.10 restructured peers/updates) | rework in `client.rs`/`convert.rs` | pin exact versions; core is small; upstream CHANGELOG followed in CI |
| Update-gap semantics differ from Pyrogram's session handling | missed/duplicated messages vs pyrogram | grammers MessageBox + peer-caching session is *more* correct; conformance corpus will quantify |
| Pyrogram quirks leaking through (quote defaults, `command` edge cases, marked-ID math, file-id trailer bug-compat, parse-mode quirks) | subtle bot breakage | fidelity contract (§4) with tests pinned to Pyrogram 2.0.106 source and real-Pyrogram-generated corpora |
| Coroutine bridge under heavy cancellation | dropped in-flight work | `Handle::spawn` + `JoinHandle` await; the `next_update` stream guard returns the stream on every exit; `stop()`'s oneshot ends tasks promptly |
| Shim collides with real pyrogram install | import shadowing | documented (`pip uninstall pyrogram`); shim importable only as the wheel's copy |
| JSON boundary costs under fan-out | latency (µs-scale) | the update hot path is dict-direct (M3); schema stays stable across both transports |
| Raw escape hatch lets bots bypass the retry policy | raw `FLOOD_WAIT`s reach user code | documented: `invoke` is verbatim, no auto-sleep (Pyrogram bots opt into raw knowingly) |

## 11. File map of the PoC

```
oxigram/
├── DESIGN.md            this document
├── README.md            build/run/usage quickstart
├── Cargo.toml           oxigram-core (cdylib → _oxigram)
├── pyproject.toml       maturin config, python-source="python"
├── src/                 Rust core (lib.rs, runtime.rs, convert.rs, command.rs,
│                        file_id.rs, migration.rs; client/ — the PyClient
│                        surface, one file per pymethod under client/methods/)
├── src/tl/              the vendored grammers schemas (api.tl, mtproto.tl)
├── python/oxigram/     pure-Python compat layer (+ bridge, parser, raw);
│                        client/ assembles the Client one method per file
│                        (methods/) over the ClientBase core (base.py)
├── python/pyrogram/     drop-in shim package (raw included)
├── python/hydrogram/    the Hydrogram-shaped shim
├── examples/
│   ├── echo_bot.py          canonical Pyrogram-style bot (runs via shim)
│   ├── notes_bot.py         groups/edit/delete/commands/raw-handler showcase
│   ├── media_bot.py         media sends/downloads/parse-modes showcase
│   ├── echo_bot_oxigram.py  same bot using native oxigram imports
│   └── echo_test.py         live-tested echo bot (OXIGRAM_SESSION_NAME override)
├── python/oxigram/convert.py   Pyrogram → oxigram session converter + inspector (CLI)
└── tests/               pytest suite (filters, dispatcher, types, media, parser
                         corpus, raw, client surface, shims, convert,
                         native-command corpus, live Telegram)
```

— end of design —
