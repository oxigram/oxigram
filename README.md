# Oxigram

**A drop-in replacement for [Pyrogram](https://pyrogram.org), powered by
[grammers](https://codeberg.org/Lonami/grammers) (native Rust MTProto).**

Bots written for Pyrogram run unchanged:

```python
from pyrogram import Client, filters

app = Client("echo_bot", api_id=..., api_hash=..., bot_token="...")

@app.on_message(filters.command("start"))
async def start(client, message):
    await message.reply_text("Hi!")

app.run()
```

…except every byte of MTProto (auth, encryption, serialization, update flow)
executes in a compiled Rust core instead of pure-Python asyncio code.

See [DESIGN.md](DESIGN.md) for the full end-to-end architecture.

## Status — M1–M3 delivered

Implemented and working (verified live against Telegram's servers):

- Bot sign-in (`bot_token`), session persistence (sqlite, `{name}.oxigram.session`)
- **User accounts (M3)**: `Client.send_code` / `sign_in` / `check_password` /
  `log_out` / `get_password_hint`, plus the interactive console flow when
  `start()` has no bot token (phone number, code, hidden 2FA password) —
  `SessionPasswordNeeded`, `PHONE_CODE_INVALID`, `PASSWORD_HASH_INVALID` and
  friends raise their Pyrogram classes
- New/edited message updates (grammers `UpdateStream`, gap resolution, catch-up)
- `Client`: `start/stop/run/idle`, async context manager, `get_me`, `send_message`,
  `edit_message_text`, `delete_messages`, `set_parse_mode`, handler decorators
- **Reply resolution, Pyrogram's `replies=1` semantics**: `Message.reply_to_message`
  is populated on updates, sends and edits — served from the client's message
  cache (10000 entries, Pyrogram's FIFO) when the message was seen before,
  otherwise fetched over the wire (`messages.getMessages` for private chats
  and basic groups, `channels.getMessages` for supergroups/channels; the
  `InputMessageReplyTo` lookup answers with the replied-to message). A
  vanished reply stays `None` (`MESSAGE_IDS_EMPTY` suppressed), the reply is
  never expanded further, and deleted messages parse with `Message.empty`
  — plus the full `Client.get_messages(chat_id, message_ids, reply_to_message_ids,
  replies)`: single id → one Message, iterable → list, `replies=0/-1` skip or
  follow the chain, reply fetches batched per level like `utils.parse_messages`
- **The media tiers, end to end (M2)**: `send_photo`, `send_document`,
  `send_video`, `send_audio`, `send_voice`, `send_animation` — each in all four
  Pyrogram input kinds (local path, bytes/`BinaryIO`, HTTP URL, `file_id` — so
  `send_video(chat, message.video.file_id)` re-sends statelessly), with thumbs
  and `force_document`; the typed objects (`Photo`, `Video`, `Audio`, `Voice`,
  `Animation`, `Document`, `Sticker`, `VideoNote`, all with Bot API-compatible
  `file_id`s), `Message.reply_*` for every kind, the media-kind filters, and
  `Message.media` as the proper `MessageMediaType` per kind
- **Polls**: `Client.send_poll` / `Message.reply_poll` — regular and quiz,
  anonymous or public, `correct_option_id` + the parsed `explanation`,
  `open_period`/`close_date` — with the layer-227 wire shapes flattened to
  Pyrogram's (`TextWithEntities` questions/answers, `Vector<int>` correct
  answers); the typed `Poll`/`PollOption` ride `Message.poll` on sends,
  edits and incoming updates alike (option counts and lengths are
  Telegram's to judge — the mapped RPC errors, like Pyrogram)
- **Downloads (M2)**: `Client.download_media` / `Message.download` (to disk or
  into memory) and `Client.get_file` — a streaming chunk generator — on top of
  grammers' DC-migrating download iterator
- **The Pyrogram parse-mode dialect (M2)**: `DEFAULT` parses combined
  Markdown+HTML exactly like Pyrogram 2.0.106 (`**bold**`, `__italic__`,
  `--underline--`, `~~strike~~`, `||spoiler||`, backticks, ```` ```lang ````
  blocks, links), `MARKDOWN` is strict, `HTML` parses the tag set, `DISABLED` is
  plain text, and `entities=` overrides everything — byte-identical output,
  pinned by a corpus generated with real Pyrogram
- **The raw TL escape hatch (M3)**: `pyrogram.raw` / `oxigram.raw` /
  `hydrogram.raw` generate every constructor of the bundled layer-227 schema
  lazily (byte-exact serializer/deserializer), and `Client.invoke(...)` runs
  any raw function on the wire
- Callback queries and inline queries (receive + `answer_callback_query` /
  `answer_inline_query` with article results)
- Inline keyboards on send/edit (`InlineKeyboardMarkup`/`InlineKeyboardButton`,
  plus hydrogram's `ikb` helper in the hydrogram shim)
- Chat administration: `get_chat_member`, `get_chat_members[_count]`,
  `ban/unban/restrict/promote_chat_member`, `pin/unpin_chat_message(s)`
- The plugin system: `plugins={"root": ..., "exclude": [...]}` plus the
  class-level `@Client.on_*` decorators Pyrogram bots rely on
- `filters`: full algebra (`&` `|` `~`), `command` (incl. `message.command`
  parsing with quoting and `@botname` suffixes — parsed natively in the Rust
  core, pinned by a shared golden corpus), `regex` (messages, callback
  queries and inline queries), `user`, `chat`,
  `private/group/channel/text/...` builtins, the media kinds, `create()`
- Handlers: `MessageHandler`, `EditedMessageHandler`, `CallbackQueryHandler`,
  `InlineQueryHandler`, `RawUpdateHandler`, handler groups,
  `StopPropagation`/`ContinuePropagation` — Pyrogram's exact dispatcher
  semantics
- The Pyrogram error hierarchy: code families (`BadRequest`, `Forbidden`,
  `Unauthorized`, …) and the named errors bots catch (`PeerIdInvalid`,
  `UserNotParticipant`, `FloodWait`, …); unresolvable chat ids map to
  `PeerIdInvalid` instead of a connection error
- `types`: `Message` (`reply_text`/`reply`/`reply_photo`/`reply_document`/
  `reply_video`/`reply_audio`/`reply_voice`/`reply_animation`/`reply_poll`/
  `download`/`edit_text`/`edit`/`delete`/`json`, quote-defaulting identical
  to Pyrogram), `User` (incl. `language_code`, `mention`), `Chat` (with bound
  member/admin methods), `ChatMember`, `ChatPrivileges`, `ChatPermissions`,
  `CallbackQuery`, `InlineQuery`, `MessageEntity`, `Poll`, `PollOption`,
  `SentCode`, `TermsOfService`
- `enums`: `ParseMode`, `ChatType`, `ChatMemberStatus`, `ChatMembersFilter`,
  `MessageEntityType`, `SentCodeType`, `PollType`; `errors`: the RPC error
  table above
- **The M3 coroutine bridge**: every native call is a pyo3 coroutine driving
  the tokio runtime — no executor thread per in-flight call — and update
  envelopes arrive as ready dicts (no JSON parse on the hot path)

Not yet (see DESIGN.md §9 roadmap): callback-query message stubs beyond
chat/id, the full inline result set, history reads (`messages.getHistory`),
sticker sending, poll vote updates (`PollHandler`/`on_poll` — the
`updateMessagePoll` stream), sync `with app:`.

A second shim ships next to `python/pyrogram`: **`python/hydrogram`**
exposes the same implementation under Hydrogram's import paths (plus
Hydrogram's `helpers`, `errors.exceptions` and a `raw.all.layer` that
reports the bundled grammers layer) — so Hydrogram bots such as EduuRobot
run unmodified.

## Build & install

Requirements: Rust ≥ 1.85, Python ≥ 3.9.

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install maturin pytest
maturin develop          # builds the Rust core and installs oxigram + pyrogram shim
pytest                   # test suite (see Testing below)
```

`pip uninstall pyrogram` first if real Pyrogram is installed — both provide the
`pyrogram` package and only one can win the import. The same applies to
real Hydrogram vs the bundled `python/hydrogram` shim.

## Running bots

Get `api_id`/`api_hash` at [my.telegram.org](https://my.telegram.org) and a
token from [@BotFather](https://t.me/BotFather), then:

```sh
export TELEGRAM_API_ID=12345
export TELEGRAM_API_HASH=0123456789abcdef0123456789abcdef
export TELEGRAM_BOT_TOKEN=123456:AA...
python examples/echo_bot.py       # canonical Pyrogram-style bot (via shim)
python examples/notes_bot.py      # groups, propagation, edit/delete, raw handler
python examples/media_bot.py      # media sends/downloads, parse modes, raw invoke
python examples/echo_bot_oxigram.py  # same bot with native oxigram imports
```

## Testing

Anything that touches MTProto is tested against Telegram's own servers.

```sh
pytest                                    # unit tests (no network) + live tests
TELEGRAM_API_ID=… TELEGRAM_API_HASH=… TELEGRAM_BOT_TOKEN=… pytest \
    tests/test_live_telegram.py -v        # live sign-in/get_me + send/edit/delete
```

The live module skips itself unless `TELEGRAM_API_ID`,
`TELEGRAM_API_HASH` and `TELEGRAM_BOT_TOKEN` are set; the send/edit/delete,
media, download and raw-invoke round-trips additionally need
`TELEGRAM_TEST_CHAT_ID` (a chat the bot may write to). `examples/echo_test.py`
is the same idea as a runnable bot with verbose logging.

## Layout

```
DESIGN.md               end-to-end design document
src/                    Rust core (PyO3 module oxigram._oxigram); the
                        PyClient surface lives in src/client/ — one file
                        per #[pymethods] method under src/client/methods/
python/oxigram/         pure-Python compatibility layer; the Client is
                        assembled one method per file in
                        python/oxigram/client/methods/
python/pyrogram/        drop-in import shim (re-exports oxigram)
python/hydrogram/        drop-in import shim for Hydrogram bots
examples/               example bots (run against real Telegram)
tests/                  pytest suite (unit + live-Telegram)
```

## Session conversion (Pyrogram → oxigram)

Migrate existing Pyrogram bots (and users!) without re-login:

```sh
python -m oxigram.convert mybot.session              # → mybot.oxigram.session
python -m oxigram.convert old.session new.oxigram.session --force
python -m oxigram.convert --inspect mybot.oxigram.session   # verify any session
```

What carries over: the MTProto auth key (+ home DC), the logged-in account
marked as self (with its access hash), and the whole peer cache (access
hashes for users, groups, supergroups and channels — so `send_message` by
chat id keeps working). The source file is only ever opened read-only.

Because authorization lives in the session, **converting a Pyrogram user
session gives oxigram working user accounts** (interactive login is also
implemented now — the converter just skips the phone-code dance). Note that
Pyrogram does not store `api_hash` anywhere — pass it (and `api_id`) to
`Client(...)` at runtime as usual.

## Known divergences from Pyrogram

| Divergence | Why / plan |
|---|---|
| unknown RPC error *names* map to their code family (any unknown 400 is a `BadRequest`) | more forgiving than Pyrogram, which raises `UnknownError`; bots can rely on `except BadRequest` |
| `CallbackQuery.message` is a stub (chat + id, no content) | the native callback envelope carries ids, not the full message; refetch is a later item |
| mime-type guessing uses the `mime_guess` crate's tables (not Pyrogram's static copy) | same results for common extensions; exotic ones differ |
| `Client.invoke` runs requests verbatim — no flood-sleep retry policy | raw callers opt into raw behavior; the typed surface keeps the retry policy |
| command names containing regex metacharacters match literally | Pyrogram splices them into a regex (and raises `re.error` on invalid ones); literal matching is intentional |
| session files are `{name}.oxigram.session` (sqlite, grammers format) | conversion from Pyrogram sessions: `python -m oxigram.convert` |
| sync `with app:` not supported (use `async with` / `run()`) | pyrogram's sync magic wraps every method; PoC skips it |
| text_mention entities whose user the session never saw bind with access hash 0 | Pyrogram drops them; a 0-hash mention fails server-side instead of silently losing the entity |
| basic-group member listings carry no `user` objects | `messages.getFullChat` returns no users; supergroups (the common case) do |

## Code quality

The repo keeps five gates green; all commands run from the project root with
`.venv` active:

```sh
pytest                                   # test suite (119 tests; live ones need
                                         # Telegram credentials, see Testing above)
cargo clippy -- -D warnings              # Rust lints
cargo fmt --check                        # Rust formatting
ruff check python examples tests         # Python lints (config in pyproject.toml)
ruff format --check python examples tests
mypy python/oxigram examples/            # type checking (stubs included)
pyright                                  # same, from the editor's perspective
```

Ruff's `pyupgrade` rewrites rely on `from __future__ import annotations`
being present (kept 3.9-compatible).

`python/oxigram/_oxigram.pyi` — the compiled core's type stub — is generated,
not hand-written: the `experimental-inspect` pyo3 feature embeds introspection
fragments in the extension module, and maturin extracts them into a stub
(signatures, defaults, docstrings). Regenerate it whenever the native surface
changes:

```sh
maturin develop --generate-stubs    # rebuild, regenerate the .pyi, reinstall
```

The generator needs the default dev profile — the release profile strips
symbols, which removes the introspection fragments (and the JSON is dead
weight there anyway). Release wheels simply ship the committed `.pyi`, so
nothing needs to introspect a stripped binary.

## License

MIT OR Apache-2.0 (dual), same as the underlying grammers/pyo3/tokio stack.
The `pyrogram` shim is a clean-room re-implementation of an API — no Pyrogram
code, docstrings, or files are used (Pyrogram is LGPL-3). See [NOTICE.md](NOTICE.md).
