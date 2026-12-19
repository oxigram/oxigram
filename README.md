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

## Features

- **Sign-in & sessions**: bot tokens, interactive user login (`send_code` /
  `sign_in` / `check_password` / `log_out`, incl. the console flow without a
  bot token), sqlite sessions (`{name}.oxigram.session`); Pyrogram's login
  errors (`SessionPasswordNeeded`, `PHONE_CODE_INVALID`, …) raise their
  Pyrogram classes
- **Messaging**: `send_message`, `edit_message_text`,
  `edit_message_caption`, `edit_message_media` (the `InputMedia*` family:
  upload, URL or `file_id`), `edit_message_reply_markup`, `delete_messages`,
  Pyrogram's reply semantics (`Message.reply_to_message` served from the
  10000-entry message cache or fetched over the wire), full
  `get_messages(..., replies=...)` with chain following; an inline
  keyboard now echoes back on every parsed message (`Message.reply_markup`)
- **History & dialogs**: `get_chat_history` / `get_dialogs` as Pyrogram's
  generators (paging, `offset`/`offset_id`/`offset_date`, `limit`) with
  the `Dialog` type (chat, top message, unread counters) and the
  `get_chat_history_count` / `get_dialogs_count` figures
- **Media end to end**: `send_photo/document/video/audio/voice/animation` in
  all four Pyrogram input kinds (path, bytes, HTTP URL, `file_id`), with
  thumbs and `force_document`; typed objects with Bot API-compatible
  `file_id`s; streaming `download_media` / `get_file` on grammers'
  DC-migrating iterator
- **The send tier**: `send_sticker` (path, bytes, URL or `file_id`),
  `send_video_note` (round video, with `thumb`/`duration`/`length`),
  `send_location`, `send_venue`, `send_contact`, `send_dice`,
  `send_media_group` (albums of the `InputMedia*` family, 2–10 members,
  per-member captions), `send_cached_media` (any `file_id`, the kind is
  the one it decodes to), `send_chat_action` (the `ChatAction` enum),
  `send_game` (bot short names) and `send_reaction` (send or retract) —
  each with its typed object (`Location`, `Venue`, `Contact`, `Dice`,
  `Game`) and Pyrogram's bound `Message.reply_*` shortcuts; media
  captions now honor `caption_entities` on every send, like Pyrogram
- **Polls**: regular and quiz, anonymous or public, layer-227 wire shapes
  flattened to Pyrogram's; `Message.poll` rides sends, edits and updates
- **Parse modes**: Pyrogram's exact combined Markdown+HTML dialect
  (`MARKDOWN`, `HTML`, `DISABLED`, `entities=` override) — byte-identical
  output, pinned by a corpus generated with real Pyrogram
- **Raw TL escape hatch**: every constructor of the bundled layer-227 schema
  via `pyrogram.raw` / `oxigram.raw` / `hydrogram.raw`, plus
  `Client.invoke(...)` to run any raw function on the wire
- **Updates**: new/edited messages (grammers `UpdateStream`, gap resolution,
  catch-up), callback and inline queries (incl. `answer_*`), inline keyboards
  on send/edit, handler groups, `StopPropagation`/`ContinuePropagation` —
  Pyrogram's exact dispatcher semantics
- **Chats**: `get_chat` (full metadata — bio/description, member count,
  invite link, linked chat, pinned message), `get_chat_member[s[_count]]`,
  `ban/unban/restrict/promote_chat_member`, `pin/unpin_chat_message(s)`
- **Plugin system**: `plugins={"root": ..., "exclude": [...]}` plus the
  class-level `@Client.on_*` decorators
- **filters**: full algebra (`&` `|` `~`), `command` (quoting, `@botname`
  suffixes), `regex`, `user`, `chat`, the builtins and media kinds, `create()`
- **Errors**: Pyrogram's full hierarchy — code families (`BadRequest`,
  `Forbidden`, …) and the named errors (`PeerIdInvalid`, `FloodWait`, …);
  unresolvable chat ids map to `PeerIdInvalid`
- **Types & enums**: `Message` (every `reply_*` helper, `download`, `edit`,
  `delete`, `json`), `User`, `Chat` (with bound admin methods), `ChatMember`,
  `CallbackQuery`, `InlineQuery`, `Poll`, and the Pyrogram enums
- **Coroutine bridge**: every native call is a pyo3 coroutine driving the
  tokio runtime — no executor thread per in-flight call

A second shim ships next to `python/pyrogram`: **`python/hydrogram`** exposes
the same implementation under Hydrogram's import paths (plus Hydrogram's
`helpers` and `raw.all.layer`) — so Hydrogram bots such as EduuRobot run
unmodified.

Not implemented yet: callback-query message stubs beyond chat/id, the full
inline result set, poll vote updates, sync `with app:`.

## Build & install

Requirements: Rust ≥ 1.85, Python ≥ 3.9.

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install maturin pytest
maturin develop          # builds the Rust core and installs oxigram + pyrogram shim
pytest                   # test suite (see Testing below)
```

`pip uninstall pyrogram` first if real Pyrogram is installed — both provide
the `pyrogram` package and only one can win the import. The same applies to
real Hydrogram.

## Running bots

Get `api_id`/`api_hash` at [my.telegram.org](https://my.telegram.org) and a
token from [@BotFather](https://t.me/BotFather), then:

```sh
export TELEGRAM_API_ID=12345
export TELEGRAM_API_HASH=0123456789abcdef0123456789abcdef
export TELEGRAM_BOT_TOKEN=123456:AA...
python examples/echo_bot.py          # canonical Pyrogram-style bot (via shim)
python examples/notes_bot.py         # groups, propagation, edit/delete, raw handler
python examples/media_bot.py         # media sends/downloads, parse modes, raw invoke
```

Every example imports `pyrogram`; `from oxigram import Client, filters`
works the same way.

## Testing

Unit tests run offline; anything that touches MTProto is tested against
Telegram's own servers.

```sh
pytest                                    # unit tests (no network) + live tests
TELEGRAM_API_ID=… TELEGRAM_API_HASH=… TELEGRAM_BOT_TOKEN=… pytest \
    tests/test_live_telegram.py -v        # live sign-in/get_me + send/edit/delete
```

The live module skips itself unless the three `TELEGRAM_*` variables above
are set; the send/media/download/raw round-trips additionally need
`TELEGRAM_TEST_CHAT_ID` (a chat the bot may write to).

## Layout

```
src/                Rust core (PyO3 module oxigram._oxigram)
python/oxigram/     pure-Python compatibility layer
python/pyrogram/    drop-in import shim (re-exports oxigram)
python/hydrogram/   drop-in import shim for Hydrogram bots
examples/           example bots (run against real Telegram)
tests/              pytest suite (unit + live-Telegram)
```

## Session conversion (Pyrogram → oxigram)

Migrate existing Pyrogram bots (and users!) without re-login:

```sh
python -m oxigram.convert mybot.session       # → mybot.oxigram.session
python -m oxigram.convert --inspect mybot.oxigram.session   # verify any session
```

The auth key (+ home DC), the logged-in account and the whole peer cache carry
over — so `send_message` by chat id keeps working. The source file is only
ever opened read-only. Converting a Pyrogram **user** session gives oxigram a
working user account (interactive login works too). Pyrogram does not store
`api_hash` — pass it and `api_id` to `Client(...)` at runtime as usual.

## Known divergences from Pyrogram

| Divergence | Why / plan |
|---|---|
| unknown RPC error *names* map to their code family (any unknown 400 is a `BadRequest`) | more forgiving than Pyrogram's `UnknownError`; `except BadRequest` keeps working |
| `CallbackQuery.message` is a stub (chat + id, no content) | the native envelope carries ids, not the full message; refetch is a later item |
| mime-type guessing uses the `mime_guess` crate | same results for common extensions; exotic ones differ |
| `Client.invoke` runs requests verbatim — no flood-sleep retry policy | raw callers opt into raw behavior; the typed surface keeps the retry policy |
| command names containing regex metacharacters match literally | Pyrogram splices them into a regex (raising `re.error` on invalid ones); literal matching is intentional |
| session files are `{name}.oxigram.session` (sqlite, grammers format) | conversion from Pyrogram sessions: `python -m oxigram.convert` |
| sync `with app:` not supported (use `async with` / `run()`) | Pyrogram's sync magic wraps every method; the native core doesn't replicate it |
| text_mention entities whose user the session never saw bind with access hash 0 | Pyrogram drops them; a 0-hash mention fails server-side instead of silently losing the entity |
| basic-group member listings carry no `user` objects | `messages.getFullChat` returns no users; supergroups (the common case) do |

## Code quality

All commands run from the project root with `.venv` active:

```sh
pytest                                   # live tests need creds, see Testing
cargo clippy -- -D warnings              # Rust lints
cargo fmt --check                        # Rust formatting
ruff check python examples tests          # Python lints (config in pyproject.toml)
ruff format --check python examples tests
mypy python/oxigram examples/            # type checking (stubs included)
pyright                                  # same, from the editor's perspective
```

`python/oxigram/_oxigram.pyi` — the compiled core's type stub — is generated,
not hand-written. Regenerate it whenever the native surface changes:

```sh
maturin develop --generate-stubs    # rebuild, regenerate the .pyi, reinstall
```

## License

MIT OR Apache-2.0 (dual), same as the underlying grammers/pyo3/tokio stack.
The `pyrogram` shim is a clean-room re-implementation of an API — no Pyrogram
code, docstrings, or files are used (Pyrogram is LGPL-3). See [NOTICE.md](NOTICE.md).
