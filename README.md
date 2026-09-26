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

## Status — proof of concept

Implemented and working (offline-verified):

- Bot sign-in (`bot_token`), session persistence (sqlite, `{name}.oxigram.session`)
- New/edited message updates (grammers `UpdateStream`, gap resolution, catch-up)
- `Client`: `start/stop/run/idle`, async context manager, `get_me`, `send_message`,
  `edit_message_text`, `delete_messages`, `set_parse_mode`, handler decorators
- `filters`: full algebra (`&` `|` `~`), `command` (incl. `message.command`
  parsing with quoting and `@botname` suffixes — parsed natively in the Rust
  core, pinned by a shared golden corpus), `regex`, `user`, `chat`,
  `private/group/channel/text/...` builtins, `create()`
- Handlers: `MessageHandler`, `EditedMessageHandler`, `RawUpdateHandler`,
  handler groups, `StopPropagation`/`ContinuePropagation` — Pyrogram's exact
  dispatcher semantics
- `types`: `Message` (`reply_text`/`reply`/`edit_text`/`edit`/`delete`,
  quote-defaulting identical to Pyrogram), `User`, `Chat`
- `enums`: `ParseMode`, `ChatType`; `errors`: `RPCError`, `FloodWait`, …

Not yet (see DESIGN.md §9 roadmap): user accounts, media, inline keyboards,
callback queries, the full RPC error table, `edit_message_text` return value.

## Build & install

Requirements: Rust ≥ 1.85, Python ≥ 3.9.

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install maturin pytest
maturin develop          # builds the Rust core and installs oxigram + pyrogram shim
pytest                   # pure-Python test suite (runs against the offline fake)
```

`pip uninstall pyrogram` first if real Pyrogram is installed — both provide the
`pyrogram` package and only one can win the import.

## Running bots

**Offline demo (no credentials, no network)** — the fake native replays a
scripted Telegram session through the *entire* stack:

```sh
OXIGRAM_FAKE_NATIVE=examples/fake_session.jsonl python examples/echo_bot.py
```

Every outbound call is printed as JSON as it "leaves" the client.

**For real** (get `api_id`/`api_hash` at [my.telegram.org](https://my.telegram.org)
and a token from [@BotFather](https://t.me/BotFather)):

```sh
export TELEGRAM_API_ID=12345
export TELEGRAM_API_HASH=0123456789abcdef0123456789abcdef
export TELEGRAM_BOT_TOKEN=123456:AA...
python examples/echo_bot.py       # canonical Pyrogram-style bot (via shim)
python examples/notes_bot.py      # groups, propagation, edit/delete, raw handler
python examples/echo_bot_oxigram.py  # same bot with native oxigram imports
```

## Layout

```
DESIGN.md               end-to-end design document
src/                    Rust core (PyO3 module oxigram._oxigram)
python/oxigram/         pure-Python compatibility layer
python/pyrogram/        drop-in import shim (re-exports oxigram)
examples/               bots + offline session script
tests/                  pytest suite (filters, dispatcher, types, full-stack)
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
session gives oxigram working user accounts** even though interactive login
isn't implemented yet. Note that Pyrogram does not store `api_hash`
anywhere — pass it (and `api_id`) to `Client(...)` at runtime as usual.

## Known divergences from Pyrogram

| Divergence | Why / plan |
|---|---|
| `edit_message_text` returns `None`, not `Message` | grammers' edit returns nothing; refetch is an M2 item |
| `RawUpdateHandler` receives the schema envelope dict, not TLObjects | raw TL escape hatch is M3 (`pyrogram.raw`) |
| parse modes map to grammers' markdown/html dialects | combined Pyrogram parser lands in M2 |
| command names containing regex metacharacters match literally | Pyrogram splices them into a regex (and raises `re.error` on invalid ones); literal matching is intentional |
| session files are `{name}.oxigram.session` (sqlite, grammers format) | conversion from Pyrogram sessions: `python -m oxigram.convert` |
| sync `with app:` not supported (use `async with` / `run()`) | pyrogram's sync magic wraps every method; PoC skips it |
| media fields on `Message` are `None` | media tiers are M2 |

## Code quality

The repo keeps five gates green; all commands run from the project root with
`.venv` active:

```sh
pytest                                   # test suite (124 tests)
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
