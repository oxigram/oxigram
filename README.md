<img align="right" src="https://raw.githubusercontent.com/oxigram/oxigram/master/assets/logo.svg" alt="oxigram logo" width="120">

# oxigram

**A Telegram client library with Pyrogram's API, powered by
[grammers](https://codeberg.org/Lonami/grammers) (native Rust MTProto).**

```python
from oxigram import Client, filters

app = Client("echo_bot", api_id=..., api_hash=..., bot_token="...")

@app.on_message(filters.command("start"))
async def start(client, message):
    await message.reply_text("Hi!")

app.run()
```

The MTProto layer (authorization, encryption, serialization, the update
stream) is grammers, compiled into a native extension; the Pyrogram API on
top of it, including the parse-mode parser and the dispatcher, is Python.

## Existing Pyrogram and Hydrogram bots

oxigram also installs `pyrogram` and `hydrogram` packages, so bots written
for Pyrogram 2.0.106 (its last release) or Hydrogram run unchanged, without
editing a single import. These two packages are compatibility layers, and
they stay frozen at the behavior those libraries had:

- Anything oxigram adds that an old bot could observe (new kinds of media,
  service messages or entities, new update types) is only delivered to
  clients created from `oxigram`. A `pyrogram.Client` or `hydrogram.Client`
  keeps seeing messages the way Pyrogram did.
- Signatures only ever gain optional keyword arguments; nothing that works
  under Pyrogram changes meaning.
- The raw API is the exception: `pyrogram.raw` exposes the schema layer
  oxigram is built on (see Features), not Pyrogram's layer 158.

New code should import `oxigram`; that is where new features are
documented. Moving a bot over is a matter of replacing `pyrogram` (or
`hydrogram`) with `oxigram` in its imports.

## Features

- **Sign-in and sessions**: bot tokens and interactive user login
  (`send_code` / `sign_in` / `check_password` / `sign_up`, password
  recovery, `log_out`), cloud passwords, sqlite sessions
  (`{name}.oxigram.session`), Pyrogram session strings
  (`session_string=`, `export_session_string`), `in_memory` sessions, and
  Pyrogram's login errors (`SessionPasswordNeeded`, `PhoneCodeInvalid`, …).
- **Messages**: `send_message`, `edit_message_text/caption/media/reply_markup`,
  `delete_messages`, `get_messages` (with reply chains), `pin_chat_message`;
  replies resolve `reply_to_message` from a 10 000-entry message cache or
  the wire. Every sender takes `disable_notification`, `schedule_date`,
  `protect_content` and `reply_markup`.
- **Media**: photos, documents, video, audio, voice, animations, stickers,
  video notes, albums (`send_media_group`) and `send_cached_media`, from a
  path, bytes, an HTTP URL or a `file_id` (Bot API-compatible ids);
  `download_media` (with progress) and the streaming `get_file`; uploads
  report `progress` too (per 512 KB part read; `stop_transmission()`
  aborts them).
- **Other content**: locations, venues, contacts, dice, games, polls
  (regular and quiz), reactions and chat actions.
- **Keyboards**: inline keyboards (callback, URL, login-URL, user,
  switch-inline, game and web-app buttons) and reply keyboards,
  `ReplyKeyboardRemove`, `ForceReply`.
- **History and dialogs**: `get_chat_history` / `get_dialogs` generators and
  their counts (user accounts only, as in Telegram).
- **Chats**: `get_chat`, members and their rights, creating, joining,
  leaving and archiving chats, titles, descriptions, photos, permissions,
  slow mode, invite links and join requests, and the bound
  `Chat`/`Message`/`CallbackQuery` methods.
- **Accounts**: profiles and profile photos, usernames, emoji statuses,
  blocking, contacts.
- **Updates**: new and edited messages, deleted messages, callback and
  inline queries (`answer_*`), chosen inline results, user statuses, polls,
  chat member changes, join requests, disconnects, and raw updates (raw TL
  with their users and chats); handler groups and
  `StopPropagation`/`ContinuePropagation` follow Pyrogram's dispatcher.
- **Parse modes**: Pyrogram's combined Markdown+HTML dialect, and
  `message.text.html` / `.markdown` to write a message's entities back,
  both checked byte for byte against corpora generated with real Pyrogram.
- **Filters**: the `&`/`|`/`~` algebra, `command`, `regex`, `user`, `chat`,
  the media, forward and service-message filters, `create()`.
- **Errors**: Pyrogram's hierarchy, with the named error for every
  Telegram error id (`FloodWait`, `MessageNotModified`, …).
- **Raw API**: every constructor of the bundled layer-233 schema under
  `pyrogram.raw` / `oxigram.raw` / `hydrogram.raw`, and `Client.invoke`.
- **Plugins**: `plugins={"root": ..., "exclude": [...]}` and the
  class-level `@Client.on_*` decorators.
- **Sync use**: as in Pyrogram, every method also works without `await`:
  `with app:`, plain scripts, and plain `def` handlers.

### Past Pyrogram 2.0.106

Available from `oxigram` (see "Existing Pyrogram and Hydrogram bots" for
what the shims show instead):

- **Forum topics**: `create_forum_topic`, `edit_forum_topic`,
  `close_forum_topic` / `reopen_forum_topic`, `delete_forum_topic`,
  `hide_general_forum_topic` / `unhide_general_forum_topic`,
  `get_forum_topics`, `get_forum_topics_by_id`; `Chat.is_forum`,
  `Message.message_thread_id` / `is_topic_message`, the topic service
  messages (`forum_topic_created`, …) and their filters.
- **Replies**: every send method takes `message_thread_id` (post in a
  forum topic) and `reply_parameters` (`ReplyParameters`: reply to a
  message in another chat, or quote part of it); `forward_messages` and
  `copy_message` take the topic too. `Message.reply_*` on a topic message
  stays in the topic, and received replies carry their `Message.quote`.
- **Message effects**: every send method takes `message_effect_id` (the
  animation played over the message, in private chats), and received
  messages carry `Message.effect_id`.
- **Formatting**: expandable blockquotes and dates
  (`MessageEntityType.EXPANDABLE_BLOCKQUOTE` and `DATE_TIME`, with
  `MessageEntity.unix_time` / `date_time_format`), written as
  `<blockquote expandable>`, `<tg-time unix=… format=…>` or Markdown's
  `![text](tg://time?unix=…&format=…)`, and read back by `.html` /
  `.markdown`. The shims' clients keep Pyrogram's dialect and see a plain
  blockquote and plain text.
- **Link previews**: `link_preview_options` (`LinkPreviewOptions`: no
  preview, another URL, small or large media, above the text) on
  `send_message` and the text edits, and `Message.link_preview_options`.
- **Captions above media**: `show_caption_above_media` on `send_photo`,
  `send_video`, `send_animation`, `send_cached_media`, the `InputMedia`
  descriptors (albums and `edit_message_media`) and the caption edits;
  `Message.show_caption_above_media` on received messages.
- **Inline buttons**: `copy_text` (`CopyTextButton`) and
  `switch_inline_query_chosen_chat` (`SwitchInlineQueryChosenChat`) on
  `InlineKeyboardButton`, sent and received.
- **Requesting users and chats**: `KeyboardButton` takes `request_users`
  (`KeyboardButtonRequestUsers`) and `request_chat`
  (`KeyboardButtonRequestChat`); the choice arrives as
  `Message.users_shared` (`UsersShared` of `SharedUser`) or
  `Message.chat_shared` (`ChatShared`), service kinds `USERS_SHARED` and
  `CHAT_SHARED`, with `filters.users_shared` and `filters.chat_shared`.
- **Rights**: `ChatPermissions` grants media kinds one by one
  (`can_send_photos`, `can_send_videos`, `can_send_video_notes`,
  `can_send_audios`, `can_send_voice_notes`, `can_send_documents`; a kind
  left out follows `can_send_media_messages`) and `can_manage_topics`;
  `ChatPrivileges` adds `can_manage_topics`, `can_post_stories`,
  `can_edit_stories` and `can_delete_stories`. All keyword-only.
- **Reactions**: `send_reaction` and `Message.react` also take a custom
  emoji id (`int`) or a list of reactions, and `add_to_recent`;
  `get_available_reactions` lists the emoji reactions Telegram offers
  (`AvailableReaction`).
- **Reaction updates** (bots administering the chat):
  `@app.on_message_reaction` gets a `MessageReactionUpdated` (who changed
  which reactions on a message) and `@app.on_message_reaction_count` a
  `MessageReactionCountUpdated` (a channel post's anonymous counts).
- **Stories**: `send_story` (an `InputMediaPhoto`/`InputMediaVideo`,
  with `StoryPrivacy`, period and pinning), `edit_story`, `delete_stories`,
  `pin_stories` / `unpin_stories`, `get_stories`, `get_chat_stories`,
  `get_pinned_stories`, `get_stories_archive`, `read_stories`,
  `export_story_link`; `Story` with bound `delete`/`edit`/`pin`/
  `download`/…; stories shared in chats as `Message.story`
  (`MessageMediaType.STORY`, `filters.story`); `@app.on_story` for posted,
  edited and deleted stories (user accounts).
- **Story interactions**: `send_story_reaction` (`Story.react`),
  `get_story_viewers` and `get_story_reactions` (`StoryInteraction`:
  views, reactions, forwards and reposts), `get_stories_views`,
  `increment_story_views`, and `report_stories` (step by step, with
  `ReportResult`).
- **Story list**: `get_all_stories` (`ChatStories` per chat, hidden ones
  too), `hide_chat_stories` / `show_chat_stories`, `hide_all_stories` /
  `show_all_stories`, `activate_stealth_mode` (`StealthMode`),
  `can_send_story`, `get_chats_to_send_stories`, `get_stories_max_ids`,
  `pin_stories_to_top` (`Story.is_pinned_to_top`) and `search_stories` by
  hashtag or cashtag.
- **Story content**: clickable `areas` on `send_story`/`edit_story` and
  `Story.areas` (`StoryAreaLocation`, `StoryAreaVenue`,
  `StoryAreaSuggestedReaction`, `StoryAreaChannelPost`, `StoryAreaLink`,
  `StoryAreaWeather`, `StoryAreaUniqueGift`, each at a
  `StoryAreaPosition`), `music` (`Story.music`), `repost_story`, and
  `forward_story` (`Story.forward`) to share a story in a chat.
- **Story albums**: `create_story_album`, `edit_story_album`,
  `delete_story_album`, `reorder_story_albums`, `get_story_albums`
  (`StoryAlbum`), `get_album_stories`, and `album_ids` on `send_story`.
- **Story updates**: besides `@app.on_story`, `@app.on_stories_read`
  (`StoriesRead`), `@app.on_story_reaction` (`StoryReactionUpdated`) and
  `@app.on_stealth_mode` (`StealthMode`).

`python/hydrogram` exposes the same implementation under Hydrogram's import
paths, with its `helpers` (`ikb`, `kb`, …) and `raw.all.layer`, so Hydrogram
bots run unmodified as well.

## Build & install

Requirements: Rust ≥ 1.85, Python ≥ 3.9.

```sh
python3 -m venv .venv && source .venv/bin/activate
pip install --group dev  # maturin and the checks (pip >= 25.1)
maturin develop          # builds the Rust core and installs oxigram and the shims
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
python examples/echo_bot.py          # an unmodified Pyrogram bot (via the shim)
python examples/notes_bot.py         # groups, propagation, edit/delete, raw handler
python examples/media_bot.py         # media sends/downloads, parse modes, raw invoke
```

`echo_bot.py` imports `pyrogram` to show the compatibility layer; the
others import `oxigram`.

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

| Divergence | Why |
|---|---|
| `CallbackQuery.message` falls back to a stub (chat and id) when the message cannot be fetched | Pyrogram drops the update instead |
| Pyrogram's internal modules (`session`, `storage`, `crypto`, `file_id`, `parser`, `mime_types`) do not exist | MTProto, sessions and file ids live in the native core; the public surface (`Client`, `types`, `enums`, `filters`, `handlers`, `raw`, `errors`, `utils`, `emoji`, `sync`) is complete |
| `on_disconnect` fires once, when the client stops | grammers reconnects dropped connections itself, so there is no disconnect to report |
| `proxy` takes SOCKS5 proxies only; other schemes are ignored with a warning. `takeout` is accepted and ignored, with a warning | grammers speaks SOCKS5 only; takeout sessions are not wired up |
| command names with regex metacharacters match literally | Pyrogram splices them into a regex (and raises on invalid ones) |
| MIME types of uploads are guessed by the `mime_guess` crate, and `guess_mime_type`/`guess_extension` use Python's `mimetypes` without Pyrogram's extra table | same results for common extensions; rare ones can differ |
| session files are `{name}.oxigram.session` (grammers' sqlite format) | convert Pyrogram sessions with `python -m oxigram.convert` |
| `.html` of crossing entities (`<b>ab<i>c</b>d</i>`) is written tag by tag | Pyrogram's output for them is mangled; Telegram does not send crossing entities |

## Development

The checks every change keeps green are listed in [AGENTS.md](AGENTS.md#verification-gates).
`python/oxigram/_oxigram.pyi` (the native module's stub) and
`python/oxigram/_rpc_errors.py` (the error classes) are generated; see
AGENTS.md for how to regenerate them.

## License

MIT OR Apache-2.0 (dual; see [LICENSE-MIT](LICENSE-MIT) and [LICENSE-APACHE](LICENSE-APACHE)),
same as the underlying grammers/pyo3/tokio stack.
The `pyrogram` shim is a clean-room re-implementation of an API — no Pyrogram
code, docstrings, or files are used (Pyrogram is LGPL-3). See [NOTICE.md](NOTICE.md).
