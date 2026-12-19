# NOTICE

This project (oxigram) is a clean-room re-implementation of the public
Pyrogram API surface (names, signatures, observable behavior) for
interoperability purposes. It contains no code, documentation, or other
expression copied from Pyrogram (LGPL-3 © 2017-present Dan).

The `python/hydrogram` shim follows the same rule for Hydrogram (LGPL-3,
© 2017-2023 Dan, © 2023-present Hydrogram): it re-exports oxigram objects
under Hydrogram's import paths, and its Hydrogram-specific extras
(`helpers.ikb`, `helpers.array_chunk`) were written from their documented
behavior, not copied.

oxigram is © 2026 Amano LLC and licensed under MIT OR Apache-2.0, at your option.

Third-party components shipped in the built wheel:

- grammers (grammers-client, grammers-session, grammers-mtsender, grammers-mtproto,
  grammers-tl-types, grammers-crypto) — MIT OR Apache-2.0, © Lonami
- pyo3 — MIT OR Apache-2.0
- tokio (and the Rust ecosystem it pulls in) — MIT OR Apache-2.0
- libsql (sqlite storage backend used by grammers-session) — MIT; it bundles
  SQLite, which is in the public domain
- mime_guess — MIT

Vendored data files:

- `scripts/rpc_errors.csv` — Telegram's RPC error ids, codes and descriptions,
  from Telethon's `telethon_generator/data/errors.csv` (MIT, © 2016-present
  LonamiWebs). The codes of ids Telegram raises under more than one code
  follow the error class Pyrogram raises for them, and the ids Telethon's
  list lacks carry oxigram's own descriptions. `scripts/gen_rpc_errors.py`
  turns it into `python/oxigram/_rpc_errors.py`.

- `src/tl/api.tl`, `src/tl/mtproto.tl` — the Telegram TL schema files as shipped
  (unmodified) inside the `grammers-tl-types` crate (MIT OR Apache-2.0, © Lonami;
  the schema text itself is Telegram's public API definition). They are parsed at
  runtime (via `grammers-tl-parser`) to build the `raw` type tree and to report
  `raw.all.layer`.
