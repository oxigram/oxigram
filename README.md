<img align="right" src="https://raw.githubusercontent.com/oxigram/oxigram/master/assets/logo.svg" alt="oxigram logo" width="120">

# oxigram

**A Pyrogram-compatible Telegram client library with a native Rust core, powered by
[grammers](https://codeberg.org/Lonami/grammers)**

```python
from oxigram import Client, filters

app = Client("echo_bot", api_id=..., api_hash=..., bot_token="...")


@app.on_message(filters.command("start"))
async def start(client, message):
    await message.reply_text("Hi!")


app.run()
```

The MTProto layer (authorization, encryption, serialization, the update
stream) is grammers, compiled into a native extension. The Pyrogram API on
top of it, including the parse-mode parser and the dispatcher, is Python.

**Documentation: [oxigram.dev/docs](https://oxigram.dev/docs/)**

## Install

```sh
pip install oxigram
```

Python ≥ 3.11; PyPI has prebuilt wheels for Linux, macOS and Windows.

> [!IMPORTANT]
> Uninstall real Pyrogram and Hydrogram first (`pip uninstall pyrogram
> hydrogram`). oxigram provides packages with the same names, and only one
> can win the import.

## Coming from Pyrogram or Hydrogram

Bots written for Pyrogram 2.0.106 or Hydrogram run unchanged: oxigram also
installs `pyrogram` and `hydrogram` packages, frozen at those libraries'
behavior, and reads and writes Pyrogram's own session files. New features
live in `oxigram`; moving a bot over means changing its imports.

- [Coming from Pyrogram](https://oxigram.dev/docs/coming-from-pyrogram/):
  imports, the frozen compatibility packages, session files.
- [New in oxigram](https://oxigram.dev/docs/new-in-oxigram/): forum topics,
  quotes, message effects, stories, reactions and more past Pyrogram 2.0.106.
- [Known divergences](https://oxigram.dev/docs/divergences/) from Pyrogram.
- [API reference](https://oxigram.dev/docs/api/oxigram/).

## Development

Building from source needs Rust ≥ 1.88:

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install --group dev  # maturin and the checks (pip >= 25.1)
maturin develop          # builds the Rust core and installs oxigram and the shims
```

```
src/                Rust core (PyO3 module oxigram._oxigram)
python/oxigram/     pure-Python compatibility layer
python/pyrogram/    drop-in import shim (re-exports oxigram)
python/hydrogram/   drop-in import shim for Hydrogram bots
examples/           example bots (run against real Telegram)
tests/              pytest suite (unit + live-Telegram)
```

The examples and the live tests read `TELEGRAM_API_ID`, `TELEGRAM_API_HASH`
and `TELEGRAM_BOT_TOKEN` (from [my.telegram.org](https://my.telegram.org) and
[@BotFather](https://t.me/BotFather)):

```sh
python examples/echo_bot.py    # an unmodified Pyrogram bot (via the shim)
python examples/notes_bot.py   # groups, propagation, edit/delete, raw handler
python examples/media_bot.py   # media sends/downloads, parse modes, raw invoke
pytest                         # unit tests (offline) + live tests
```

Live tests skip themselves without those variables; the send/media/download
round-trips also need `TELEGRAM_TEST_CHAT_ID` (a chat the bot may write to).
Every change keeps the checks in
[AGENTS.md](AGENTS.md#verification-gates) green; it also says how to
regenerate the generated files.

## License

MIT OR Apache-2.0 (dual; see [LICENSE-MIT](LICENSE-MIT) and
[LICENSE-APACHE](LICENSE-APACHE)), same as the underlying grammers/pyo3/tokio
stack.

The `pyrogram` shim is a clean-room re-implementation of an API: no Pyrogram
code, docstrings or files are used (Pyrogram is LGPL-3). See
[NOTICE.md](NOTICE.md).
