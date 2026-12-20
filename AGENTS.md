# AGENTS.md

## What this is

Pyrogram drop-in Telegram client library: a native Rust core (`src/`, PyO3 + grammers, built as `oxigram._oxigram`), a pure-Python compat layer (`python/oxigram/`), and import shims (`python/pyrogram/`, `python/hydrogram/`) that re-export it so existing Pyrogram/Hydrogram bots run unchanged. `README.md` documents the feature surface and known divergences from Pyrogram.

## Setup gotchas

- Real Pyrogram/Hydrogram must be uninstalled (`pip uninstall pyrogram`) — the shim provides the same package name and only one can win the import.
- Rust changes are invisible to Python until `maturin develop` rebuilds and reinstalls the extension.
- Supported Pythons are the last five minor versions, 3.11–3.15: the floor is 3.11 (`requires-python`, ruff `target-version`) even though the dev venv is 3.14. Moving the window means `pyproject.toml` (floor and classifiers), both workflows and `RELEASING.md`. Every module keeps `from __future__ import annotations` — ruff's pyupgrade rewrites depend on it.

## Conventions an agent would miss

- **One method per file on both sides of the bridge.** Native `PyClient` methods: one `#[pymethods]` file each in `src/client/methods/`, registered in that directory's `mod.rs`. Python `Client` methods: one file each in `python/oxigram/client/methods/`. Match the pattern; don't lump methods into existing files.
- **Docstrings are the API reference.** oxigram.dev renders them with griffe (google style): every `Client` method gets a page of its own. A public method documents every parameter under `Args:` in signature order, then `Returns:` (or `Yields:`), `Raises:` for exceptions our code raises on purpose, and an `Example:` with a fenced block using `app`. Shared parameters (`chat_id`, `reply_to_message_id`, `progress`, …) use the same wording everywhere: copy it from `send_message`/`send_photo`. Types document their attributes under `Attributes:` with types, enum members get an attribute docstring each. Link with Sphinx roles (``:meth:`Client.send_photo` ``, ``:class:`~oxigram.types.Message` ``). `tests/test_docstrings.py` enforces the structure. A new `Client` method also needs a category in the website's `src/data/client-methods.ts` (it shows under "Other" until then), and a new bound method on a type (async, or returning an async iterator) an entry in its `src/data/bound-methods.ts` (its page exists either way, but has no sidebar link).
- Native methods parse their arguments (entities, markup, media inputs) while holding the GIL, then do their work in `self.run(|ctx| async move { … })` (`src/client/context.rs`): resolve chats with `ctx.peer_ref(chat_id)` and feed every reply's users/chats through `ctx.ingest_*`, which keeps both peer caches in sync. Media sends go through the shared sender and `MediaKind` table in `src/client/media.rs`.
- The core never parses text: Python runs the parse-mode parser and sends text plus an entity list. Every sender takes one `send_options` dict, built by `ClientBase._send_options` and deserialized into `SendOptionsArg` (silent, schedule date, protect content, reply-to, effect, caption above media).
- `python/oxigram/_oxigram.pyi` is **generated, never hand-edited**: regenerate with `maturin develop --generate-stubs` after any native-surface change. Stub generation only works in the default dev profile — the release profile strips the introspection fragments. Ruff already excludes the file.
- pyo3's `extension-module` feature is deliberately **not** enabled in `Cargo.toml` — maturin sets `PYO3_BUILD_EXTENSION_MODULE` instead, which is what keeps `cargo test` linking libpython. Don't add it.
- `python/oxigram/emoji.py` is **generated** from Unicode's emoji-test.txt: run `python scripts/gen_emoji.py` (it downloads the pinned version). Its naming rules keep every `pyrogram.emoji` name.
- Errors cross the bridge as JSON payloads; `python/oxigram/errors.py` maps them onto the Pyrogram error hierarchy. The named error classes in `python/oxigram/_rpc_errors.py` are **generated**: edit `scripts/rpc_errors.csv` and run `python scripts/gen_rpc_errors.py`. Updates arrive as ready dicts (`"v": 1` envelopes — see `tests/conftest.py:envelope()`). Nothing else crosses as JSON text: native methods return schema values as `Schema` and take structured arguments as typed `Arg<T>` (serde structs, `src/client/bridge.rs`), both plain dicts and lists on the Python side; test fakes reply with dicts too.
- Session files are Pyrogram's own sqlite layout (`src/session.rs`, schema v3), and Pyrogram must still open any file oxigram wrote: never alter Pyrogram's tables or how it reads them. Data only oxigram needs goes in its own `oxigram_*` tables. `tests/pyrogram.session` was written by real Pyrogram (gitignore exception); don't regenerate it casually.
- `python/pyrogram/` and `python/hydrogram/` are re-export glue by design; pyright ignores their `types`/`errors` files. Implementation work goes in `python/oxigram/`.
- **The shims are frozen at Pyrogram 2.0.106.** `pyrogram.Client` and `hydrogram.Client` are `oxigram.client.legacy.Client`, which only sets `_legacy = True`. Anything new that an old bot could observe (a new `MessageMediaType`/`MessageServiceType`/`MessageEntityType` value being emitted, a new update kind reaching an existing handler, a changed default) must check `client._legacy` and keep Pyrogram's behavior there, with a test through the shim. Purely additive surface needs no check: new methods, new keyword-only arguments, new attributes and types (code written for Pyrogram never reads them). Gate enum values in `_compat.py`, and keep new filter and handler names out of the shims' explicit lists (`NEW_IN_OXIGRAM` in `tests/test_shim.py`). The raw API is exempt: it follows the bundled layer.

## Commit messages

Conventional Commits, scope optional: `type(scope): summary` or `type: summary`.

```
feat: add Client.send_sticker
fix(shims): correct the hydrogram error re-exports
```

Types in use: `feat`, `fix`, `docs`, `refactor`, `test` (plus `chore`/`build`/`ci` for tooling).

These messages are the changelog: git-cliff (`cliff.toml`) turns `feat`, `fix`, `perf`, `refactor`, `docs` and `revert` commits into `CHANGELOG.md` and the release notes, and skips the rest. Write the summary for a user reading the changelog. Don't edit `CHANGELOG.md` by hand: `scripts/release.py` regenerates it (see `RELEASING.md`). The version lives only in `Cargo.toml`.

## Verification gates

All from the project root with `.venv` active; keep all of them green:

```sh
pytest                                   # unit (no network) + live tests
cargo test                               # Rust unit tests + golden corpora
cargo clippy -- -D warnings
cargo fmt --check
ruff check python examples tests
ruff format --check python examples tests
mypy python/oxigram examples/            # exact paths matter — no mypy config file, shims/tests are not in scope
pyright                                  # config in pyrightconfig.json
```

## Testing quirks

- `pytest` silently skips live tests without creds; they are not failing. `tests/test_live_telegram.py` needs `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`, `TELEGRAM_BOT_TOKEN`; the send/media/download/raw round-trips additionally need `TELEGRAM_TEST_CHAT_ID` (a chat the bot may write to). Live tests hit Telegram's real servers.
- Golden corpora pin Pyrogram 2.0.106 behavior: `tests/parse_command.jsonl` is run by **both** `cargo test` (Rust parsing, `src/command.rs`) and `tests/test_native_parse.py` — keep both sides passing it. `tests/parse_mode_corpus.json` pins the parse-mode dialect byte-for-byte, and `tests/unparse_corpus.json` the `Message.text.html`/`.markdown` output; both were generated with real Pyrogram, don't regenerate casually.
- `examples/` are runnable bots against live Telegram (same env vars), not test fixtures.
