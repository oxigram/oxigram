# NOTICE

This project (oxigram) is a clean-room re-implementation of the public
Pyrogram API surface (names, signatures, observable behavior) for
interoperability purposes. It contains no code, documentation, or other
expression copied from Pyrogram (LGPL-3 © 2017-present Dan).

Oxigram is licensed under MIT OR Apache-2.0, at your option.

Third-party components shipped in the built wheel:

- grammers (grammers-client, grammers-session, grammers-mtsender, grammers-mtproto,
  grammers-tl-types, grammers-crypto) — MIT OR Apache-2.0, © Lonami
- pyo3 — MIT OR Apache-2.0
- tokio (and the Rust ecosystem it pulls in) — MIT OR Apache-2.0
- libsql (sqlite storage backend used by grammers-session) — MIT
