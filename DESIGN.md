# Oxigram — End-to-End Design

> A drop-in replacement for **Pyrogram** whose MTProto engine is **grammers** (native Rust),
> exposed to Python through PyO3. The Python surface stays Pyrogram-shaped; the network layer
> underneath becomes a compiled native module.

**Status:** design + proof of concept (bot login, message updates, filters/handlers, send/reply/edit/delete, photo send/reply).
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
| `pyrogram.raw.*` | **not provided** — raw TL access is roadmap via grammers `tl` re-export |

The `pyrogram` package shipped by the wheel is a thin shim (`from oxigram.client import *`-style
re-exports) so bots import it unchanged. Installing alongside real Pyrogram is unsupported
(one of them wins the import — documented).

### Threading/process model (PoC)

One process, three kinds of threads:

```
main thread            asyncio loop        handlers (Python coroutines)
  │                        ▲ await
  ├─ executor threads  ────┘  asyncio.get_running_loop().run_in_executor(...)
  │     each blocking native call:
  │       1. Python worker thread enters _oxigram method
  │       2. py.detach(...)     ← GIL RELEASED for the whole call
  │       3. RUNTIME.block_on(future)  ← grammers future driven
  │       4. re-attach, return String (JSON) / primitives
  │
  └─ tokio worker threads (Rust): SenderPoolRunner, timers, DC connections
```

- Python owns the event loop and all *policy*: dispatcher, filters, handlers, retries visible to
  users. Rust owns only *mechanics*: sockets, crypto, serialization, update gap resolution.
- Every blocking native call runs through a **dedicated** `ThreadPoolExecutor` on the Python side
  (never the default executor) and releases the GIL on the Rust side (`Python::detach`), so the
  loop never stalls behind network I/O.
- `stop()` is prompt: `next_update` is wrapped in `tokio::select!` against a cancellation oneshot.

**Production upgrade path (M3):** replace the thread-per-call bridge with `pyo3::coroutine`
awaitables that spawn the future onto tokio via `Handle::spawn` — zero extra threads per
in-flight call, true cancellation. The Python layer needs no changes; it awaits the same methods.
The PoC deliberately uses the blocking bridge because it is simple, robust across pyo3 versions,
and the concurrency profile of a bot (≤ tens of in-flight calls) makes the thread cost irrelevant.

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

// message
{"v":1,"id":42,"text":"hi","caption":null,"date":1690000000,"outgoing":false,
 "service":false,"chat":{…},"from_user":{…},"sender_chat":null,
 "reply_to_message_id":null,"media":false,"photo":null}

// update envelope  (type: new_message|edited_message|raw)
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
| `start_updates(catch_up)` | — | builds grammers `UpdateStream` from the pool receiver |
| `next_update()` | → update JSON or `None` | `None` = stopped; cancellable by `stop()` |
| `get_me()` | → user JSON | cached after sign-in |
| `send_message(chat_id, text, parse_mode, reply_to_id, link_preview)` | → message JSON | parse_mode: `"markdown"\|"html"\|"none"` |
| `send_photo(chat_id, photo, file_name, caption, parse_mode, has_spoiler, ttl_seconds, disable_notification, reply_to_id, reply_markup_json)` | → message JSON | `photo` is a local path, bytes, an HTTP(S) URL or a photo `file_id` (Pyrogram's four kinds, in its resolution order); raw `messages.sendMedia` |
| `edit_message_text(chat_id, message_id, text, parse_mode, link_preview)` | → message JSON | raw `messages.editMessage`; the reply's `updateEditMessage` carries the edited message |
| `delete_messages(chat_id, message_ids)` | → `int` | count deleted |
| `resolve_username(username)` | → chat JSON or `None` | caches PeerRef |
| `stop()` | — | cancels `next_update`, syncs update state, quits pool |

Plus module-level functions and constants: `parse_command` (the command-parsing
hot path used by `filters.command`, §4.2 — pure, no client state, pinned by the
shared golden corpus `tests/parse_command.jsonl`),
`build_session` (Pyrogram session conversion, §9), `CORE_VERSION`, schema `v`.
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
  `resolve_peer` contract for strings.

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

- `reply_text(text, quote=None, …)` with Pyrogram's default: **quote=False in private chats,
  True otherwise**; `reply` is an alias of `reply_text` (verified against 2.0.106 — it has no
  separate `respond`/`answer`).
- `reply_photo(photo, quote=None, caption="", …)` — same quote defaulting, `photo` accepts
  the same four input kinds as `Client.send_photo`.
- `edit_text(text, ...)` (alias `edit`), `delete(revoke=True)`.
- `Message.text` is `None` for service and empty messages; media captions go to `.caption`
  (grammers reports caption via `text()`; the converter re-routes when `media()` is set).
- `Message.media` is `MessageMediaType.PHOTO` for photos (Pyrogram's enum) and `True` for
  other media kinds; `Message.photo` is the `Photo` with Bot API-compatible
  `file_id`/`file_unique_id` (§2.2).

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

Pyrogram's default parses a *combined* Markdown+HTML dialect; grammers offers pulldown-cmark
markdown and html5ever HTML builders. PoC mapping: `DEFAULT`/`MARKDOWN` → grammers markdown,
`HTML` → grammers html, `DISABLED` → plain text. Documented dialect difference (e.g. markdown
underline/heading rules); full Pyrogram parser compatibility is an M2 conformance item.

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
               maturin generate-stubs); exception types; version consts
  runtime.rs   static tokio Runtime (multi-thread, lazily init'd OnceLock)
  client.rs    PyClient: session+SenderPool wiring, peer cache, methods
  convert.rs   pure fns: grammers types → serde_json::Value (unit-testable)
  command.rs   pure fns: Pyrogram command parsing (unit-testable; golden
               corpus shared with the pytest suite)
  file_id.rs   pure fns: the Bot API / TDLib file_id wire format (pack/
               unpack photos; golden-vector-pinned, unit-testable)
  migration.rs Pyrogram → oxigram session writing via the Session trait

target layout (M2+):
  oxigram-core   # no pyo3; grammers orchestration, JSON out — reusable by CLI/daemon
  oxigram-py    # thin PyO3 binding over oxigram-core
```

Key mechanics:

- **Runtime**: one global `tokio::Runtime` (multi-thread), created lazily on first client.
  The `SenderPoolRunner` is spawned onto it; every Python-originated call does
  `py.detach(|| runtime().block_on(future))`. `block_on` from many threads concurrently is
  supported by design of the multi-thread runtime (the reactor is shared).
- **GIL discipline**: nothing Rust touches Python objects while detached; results are
  `serde_json::Value` → `String` produced *before* re-attaching. No Rust→Python callbacks at
  all in the PoC (Python pulls updates; Rust never pushes) — this removes an entire class of
  deadlock/lifecycle bugs and keeps the core usable from a non-Python host later.
- **Cancellation**: each `next_update` registers a oneshot sender under a mutex with the
  `stopped` flag checked under the same lock (no lost-wakeup race); `stop()` fires it, syncs
  update state, `handle.quit()`s the pool.
- **Errors**: `PyErr` built from `InvocationError` (`Rpc` → `RPCError{code,name,value}`;
  `Dropped`/`Io`/`Transport` → `OxigramError` with context). `serde_json`/session open faults
  are bridge errors.

### Update pipeline (end to end)

```
telegram ─MTProto→ SenderPoolRunner ─UpdatesLike→ UpdateStream (gap resolution, ordering)
  → PyClient::next_update ─convert.rs→ {"v":1,"type":"new_message","message":{…}} (String)
  → Python worker thread parses JSON → builds Message/User/Chat → asyncio.Queue
  → dispatcher worker tasks → filter algebra → handler coroutine → bound methods
       → e.g. Message.reply_text → Client.send_message → executor thread → native
       → grammers send_message → MTProto → Telegram
```

## 6. Python layer layout

```
python/oxigram/
  __init__.py     Client, idle, StopPropagation, ContinuePropagation, __version__
  bridge.py       native module loader (the compiled Rust extension)
  client.py       Client (lifecycle, executor, dispatcher wiring, high-level methods)
  dispatcher.py   Dispatcher + worker tasks (pyrogram semantics, §4.1)
  filters.py      Filter algebra + built-ins (§4.2)
  handlers/       Handler, MessageHandler, EditedMessageHandler, RawUpdateHandler
  types/          Message (bound methods), User, Chat, Photo, Thumbnail —
                  constructed from schema dicts
  enums.py        ParseMode, ChatType, MessageMediaType, … (pyrogram values
                  via AutoName-style str enum)
  errors.py       RPCError family
python/pyrogram/  the drop-in shim (re-exports oxigram symbols under pyrogram paths)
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
  shim from one wheel; `module-name = "oxigram._oxigram"` places the extension inside the
  package (no top-level namespace pollution beyond the two packages).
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
| Rust converters | `cargo test` | schema golden JSON (user/chat/message/envelope), marked-ID math |
| Command parsing | `cargo test` + pytest, shared corpus | `tests/parse_command.jsonl`: quoting, escapes, `@bot` suffixes, prefixes, case — the real native core must agree with Pyrogram 2.0.106 |
| Python filters | pytest | regex, algebra short-circuit, set filters |
| Python dispatcher | pytest | group ordering, first-match-wins, Continue/StopPropagation, worker stop semantics |
| Types & bound methods | pytest | quote defaulting, text/caption routing, propagation methods |
| **Full stack, live** | pytest `tests/test_live_telegram.py`, real api_id/hash/token | sign-in, `get_me`, send/edit/delete round-trip — against Telegram's own servers; skipped without credentials |
| Full stack, manual | `examples/echo_test.py`, real credentials | long-running smoke bot with verbose logging |
| Conformance (M2) | record/replay corpus | same bot run against pyrogram and oxigram, comparing outbound requests |

MTProto behavior is verified against Telegram's production servers, so what
the tests pass is what users see.

## 9. Roadmap

- **M1 — PoC (this repo)**: bot login, new/edited message updates, dispatcher+filters+handlers,
  send/reply/edit/delete/get_me/resolve, `pyrogram` shim, live-verified examples, tests.
- **M2 — daily-driver bots**: media send/receive + streaming upload/download (the
  big remaining item; ~~photos~~ ✅ *the first media tier is delivered: `send_photo`
  in all four Pyrogram input kinds (path/bytes/URL/file_id), `Message.reply_photo`,
  the `Photo`/`Thumbnail` types with Bot API-compatible `file_id`s packed by the
  native core (`src/file_id.rs`), `MessageMediaType`, `filters.photo`, and photo
  messages through every message path — updates, send echoes, private short-sent
  echoes*), parse-mode conformance (Pyrogram markdown/html dialect ported
  into the Python layer so output is byte-identical), more filters.
  ~~callback queries, inline mode, full error-class table, plugin system~~ ✅ *delivered:
  callback queries (+`answer_callback_query`), inline queries (+`answer_inline_query`
  with article results), inline keyboards on send/edit, the plugin system
  (`plugins=` loader + class-level `@Client.on_*` decorators), the RPC error
  hierarchy (code families + named errors), chat administration (member/ban/restrict/
  promote/pin), bound `Chat` methods, `User.language_code`/`mention`, `Message.json`,
  and a second import shim: `python/hydrogram` (EduuRobot runs on it live, 115
  handlers).*
- **M3 — parity & performance**: user login (+2FA), ~~Pyrogram `.session` **migration tool**~~
  ✅ *delivered in the PoC — `python -m oxigram.convert` (validated live: a real Pyrogram
  2.0.106 bot session converted and reused by oxigram with no re-login; also unlocks
  user-account sessions via conversion)*, pyo3 coroutine bridge (no thread-per-call),
  direct-dict hot path behind schema v1, `pyrogram.raw` escape hatch via grammers `tl`.
- **M4 — ecosystem**: abi3 wheels + CI matrix, docs site, `oxigram daemon` (out-of-process core
  serving multiple language bindings over the same JSON schema), type stubs ✅ *partially
  delivered: the native module ships `_oxigram.pyi`, auto-generated from pyo3's
  `experimental-inspect` introspection via `maturin develop --generate-stubs`*.

## 10. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| grammers is pre-1.0; API churn (0.7→0.10 restructured peers/updates) | rework in `client.rs`/`convert.rs` | pin exact versions; core is small; upstream CHANGELOG followed in CI |
| Update-gap semantics differ from Pyrogram's session handling | missed/duplicated messages vs pyrogram | grammers MessageBox + peer-caching session is *more* correct; conformance corpus will quantify |
| Pyrogram quirks leaking through (quote defaults, `command` edge cases, marked-ID math) | subtle bot breakage | fidelity contract (§4) with tests pinned to Pyrogram 2.0.106 source |
| Thread-per-call bridge under heavy concurrency | thread-pool exhaustion | sized dedicated executor; M3 coroutine bridge is a drop-in |
| Shim collides with real pyrogram install | import shadowing | documented (`pip uninstall pyrogram`); shim importable only as the wheel's copy |
| JSON boundary costs under fan-out | latency (µs-scale) | measured before M3 switch; schema stays stable across both transports |

## 11. File map of the PoC

```
oxigram/
├── DESIGN.md            this document
├── README.md            build/run/usage quickstart
├── Cargo.toml           oxigram-core (cdylib → _oxigram)
├── pyproject.toml       maturin config, python-source="python"
├── src/                 Rust core (lib.rs, runtime.rs, client.rs, convert.rs,
│                        command.rs, file_id.rs, migration.rs)
├── python/oxigram/      pure-Python compat layer (+ bridge)
├── python/pyrogram/     drop-in shim package
├── examples/
│   ├── echo_bot.py          canonical Pyrogram-style bot (runs via shim)
│   ├── notes_bot.py         groups/edit/delete/commands/raw-handler showcase
│   ├── echo_bot_oxigram.py  same bot using native oxigram imports
│   └── echo_test.py         live-tested echo bot (OXIGRAM_SESSION_NAME override)
├── python/oxigram/convert.py   Pyrogram → oxigram session converter + inspector (CLI)
└── tests/               pytest suite (filters, dispatcher, types, client, shim,
                        convert, native-command corpus, live Telegram)
```

— end of design —
