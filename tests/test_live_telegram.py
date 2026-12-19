"""Live tests against Telegram's own servers.

The module is skipped unless credentials are provided:

    export TELEGRAM_API_ID=...      # from https://my.telegram.org
    export TELEGRAM_API_HASH=...
    export TELEGRAM_BOT_TOKEN=...   # from @BotFather

The send/edit/delete round-trip additionally needs a chat the bot may
write to (a private chat someone opened with the bot via /start, or a
group it is member of):

    export TELEGRAM_TEST_CHAT_ID=...    # numeric id or @username
"""

from __future__ import annotations

import asyncio
import os
import struct
import zlib

import pytest
from oxigram import Client
from oxigram.enums import MessageMediaType
from oxigram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Photo,
)

API_ID = os.environ.get("TELEGRAM_API_ID")
API_HASH = os.environ.get("TELEGRAM_API_HASH")
BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
TEST_CHAT = os.environ.get("TELEGRAM_TEST_CHAT_ID")

pytestmark = pytest.mark.skipif(
    not (API_ID and API_HASH and BOT_TOKEN),
    reason="live Telegram credentials not set "
    "(TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_BOT_TOKEN)",
)


def make_client(tmp_path, name="live_test"):
    return Client(
        name,
        api_id=int(API_ID),
        api_hash=API_HASH,
        bot_token=BOT_TOKEN,
        workdir=str(tmp_path),
        workers=1,
    )


def png_bytes(width=64, height=64):
    """A small valid PNG (solid color), built with the stdlib only."""

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)  # 8-bit RGB
    scanlines = b"".join(b"\x00" + bytes([0x30, 0x70, 0xC0]) * width for _ in range(height))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(scanlines))
        + chunk(b"IEND", b"")
    )


def test_sign_in_and_get_me(tmp_path):
    async def main():
        app = make_client(tmp_path)
        async with app:
            assert app.me is not None
            assert app.me.is_bot is True
            assert app.me.id == app.id
            assert app.me.username == app.username

            me = await app.get_me()
            assert me.id == app.me.id
            assert me.is_bot is True

            # starting twice is a client error, like Pyrogram
            with pytest.raises(ConnectionError):
                await app.start()

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_send_edit_delete_roundtrip(tmp_path):
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path)
        async with app:
            sent = await app.send_message(chat_id, "oxigram live test")
            assert sent.id is not None
            assert sent.text == "oxigram live test"
            assert sent.outgoing is True

            edited = await app.edit_message_text(chat_id, sent.id, "oxigram live test (edited)")
            assert isinstance(edited, type(sent))
            assert edited.id == sent.id
            assert edited.text == "oxigram live test (edited)"

            deleted = [sent.id]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_reply_message_roundtrip(tmp_path):
    """`Message.reply_to_message` end to end: a sent reply carries the
    replied-to message (Pyrogram's `replies=1` send path), `get_messages`
    fetches by id and by reply, and a deleted message parses as empty."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path, "live_reply_test")
        async with app:
            original = await app.send_message(chat_id, "oxigram reply source")
            reply = await app.send_message(
                chat_id, "oxigram reply", reply_to_message_id=original.id
            )

            # the sent reply resolves its reply over the wire (or from the
            # message cache, since `original` was just parsed)
            assert reply.reply_to_message_id == original.id
            assert reply.reply_to_message is not None
            assert reply.reply_to_message.id == original.id
            assert reply.reply_to_message.text == "oxigram reply source"

            # the id lookup
            fetched = await app.get_messages(chat_id, original.id)
            assert fetched.id == original.id
            assert fetched.text == "oxigram reply source"

            # the reply lookup: pass the replying id, get the reply target
            target = await app.get_messages(chat_id, reply_to_message_ids=reply.id)
            assert target.id == original.id

            # the list form with its batched reply resolution
            pair = await app.get_messages(chat_id, [original.id, reply.id])
            assert [m.id for m in pair] == [original.id, reply.id]
            assert pair[1].reply_to_message is not None
            assert pair[1].reply_to_message.id == original.id

            # a deleted message comes back with Pyrogram's empty flag
            deleted = [original.id]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)
            deleted = await app.get_messages(chat_id, original.id)
            assert deleted is not None
            assert deleted.empty is True
            assert deleted.text is None

            deleted = [reply.id]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_send_photo_roundtrip(tmp_path):
    """The photo tier end to end: upload by path, reply, resend by file_id."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        photo_path = tmp_path / "live_test_photo.png"
        photo_path.write_bytes(png_bytes())

        app = make_client(tmp_path)
        async with app:
            sent = await app.send_photo(chat_id, str(photo_path), caption="oxigram live photo test")
            assert sent.id is not None
            assert sent.caption == "oxigram live photo test"
            assert sent.media == MessageMediaType.PHOTO
            assert isinstance(sent.photo, Photo)
            assert sent.photo.file_id
            assert sent.photo.width and sent.photo.height

            # the bound method, replying to the photo we just sent
            replied = await sent.reply_photo(png_bytes(), quote=True)
            assert replied.reply_to_message_id == sent.id
            assert isinstance(replied.photo, Photo)

            # the stateless resend: the packed file_id carries the identity
            resent = await app.send_photo(chat_id, sent.photo.file_id)
            assert isinstance(resent.photo, Photo)
            assert resent.photo.file_id

            # invalid file ids are Pyrogram's ValueError
            with pytest.raises(ValueError):
                await app.send_photo(chat_id, "not-a-file-id")

            deleted = [sent.id, replied.id, resent.id]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_edit_media_roundtrip(tmp_path):
    """The edit tier end to end: caption edits, markup-only edits, and
    media replacement — by upload and by the packed file_id (Pyrogram's
    `edit_message_media` flow)."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        photo_path = tmp_path / "edit_source.png"
        photo_path.write_bytes(png_bytes())

        app = make_client(tmp_path, "live_edit_test")
        async with app:
            sent = await app.send_photo(chat_id, str(photo_path), caption="original caption")
            assert sent.caption == "original caption"

            # caption edit — the text-edit path under the hood
            edited = await app.edit_message_caption(chat_id, sent.id, "new **caption**")
            assert edited.id == sent.id
            assert edited.caption == "new caption"
            assert isinstance(edited.photo, Photo)
            assert edited.caption_entities[0].type == "bold"

            # markup-only edit — the keyboard rides along on the echo
            markup = InlineKeyboardMarkup([[InlineKeyboardButton("go", callback_data="go")]])
            marked = await app.edit_message_reply_markup(chat_id, sent.id, markup)
            assert isinstance(marked.reply_markup, InlineKeyboardMarkup)
            assert marked.caption == "new caption"  # nothing else moved
            assert isinstance(marked.photo, Photo)

            # media replacement by upload; caption=None keeps the caption
            replaced = await app.edit_message_media(
                chat_id, sent.id, InputMediaPhoto(png_bytes(), caption=None)
            )
            assert replaced.caption == "new caption"
            assert isinstance(replaced.photo, Photo)
            assert replaced.photo.file_id

            # media replacement by file_id; the default caption clears it
            other = await app.send_photo(chat_id, png_bytes())
            by_id = await app.edit_message_media(
                chat_id, sent.id, InputMediaPhoto(other.photo.file_id, caption="by file id")
            )
            assert by_id.caption == "by file id"
            assert isinstance(by_id.photo, Photo)

            # the bound Message shortcuts
            bound = await by_id.edit_caption("bound caption")
            assert bound.caption == "bound caption"
            cleared = await bound.edit_reply_markup()
            assert cleared.reply_markup is None

            # invalid file ids are Pyrogram's ValueError, here too
            with pytest.raises(ValueError):
                await app.edit_message_media(chat_id, sent.id, InputMediaPhoto("not-a-file-id"))

            deleted = [sent.id, other.id]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_send_document_family_roundtrip(tmp_path):
    """The document tier end to end: document, video, voice, animation —
    each sent by path/bytes, received with its typed object, and re-sent
    by the packed file_id."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path)
        async with app:
            ids = []

            doc_path = tmp_path / "live_test_doc.bin"
            doc_path.write_bytes(b"oxigram live document payload" * 64)
            doc = await app.send_document(chat_id, str(doc_path), caption="doc tier")
            assert doc.media == MessageMediaType.DOCUMENT
            assert isinstance(doc.document, type(doc).document.__class__)
            assert doc.document.file_name == "live_test_doc.bin"
            assert doc.caption == "doc tier"
            ids.append(doc.id)

            resent = await app.send_document(chat_id, doc.document.file_id)
            assert resent.document is not None
            assert resent.document.file_size == doc.document.file_size
            ids.append(resent.id)

            voice = await app.send_voice(chat_id, b"oxigram" * 8, duration=1, caption="voice")
            assert voice.media == MessageMediaType.VOICE
            assert voice.voice is not None
            assert voice.voice.duration == 1
            ids.append(voice.id)

            animation = await app.send_animation(
                chat_id, png_bytes(), duration=1, width=64, height=64, caption="gif"
            )
            assert animation.media == MessageMediaType.ANIMATION
            assert animation.animation is not None
            assert (animation.animation.width, animation.animation.height) == (64, 64)
            ids.append(animation.id)

            video_path = tmp_path / "live_test_video.mp4"
            video_path.write_bytes(png_bytes())  # a real codec is not needed: the attributes travel
            video = await app.send_video(
                chat_id, str(video_path), duration=2, width=64, height=64, caption="video"
            )
            assert video.media == MessageMediaType.VIDEO
            assert video.video is not None
            assert (video.video.width, video.video.height) == (64, 64)
            ids.append(video.id)

            assert await app.delete_messages(chat_id, ids) == len(ids)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_send_tier_roundtrip(tmp_path):
    """The send tier end to end: location, venue, contact, dice, video
    note, chat actions, media groups, cached media and reactions — each
    sent, received with its typed object and re-sent where the wire allows
    it. (Stickers need a real .webp asset and games a BotFather game, so
    their mock-marshaled paths stay unit-tested.)"""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        from oxigram import errors
        from oxigram.enums import ChatAction

        app = make_client(tmp_path)
        async with app:
            ids = []

            # chat actions: the "typing…" indicator and its cancellation
            assert await app.send_chat_action(chat_id, ChatAction.TYPING) is True
            assert await app.send_chat_action(chat_id, ChatAction.CANCEL) is True
            assert await app.send_chat_action(chat_id, "upload_photo") is True

            location = await app.send_location(chat_id, -23.55, -46.65)
            assert location.media == MessageMediaType.LOCATION
            assert abs(location.location.latitude + 23.55) < 0.01
            assert abs(location.location.longitude + 46.65) < 0.01
            ids.append(location.id)

            venue = await app.send_venue(chat_id, -23.55, -46.65, "Venue title", "Venue address")
            assert venue.media == MessageMediaType.VENUE
            assert venue.venue.title == "Venue title"
            assert venue.venue.address == "Venue address"
            assert abs(venue.venue.location.latitude + 23.55) < 0.01
            ids.append(venue.id)

            contact = await app.send_contact(chat_id, "+1-123-456-7890", "Name", last_name="McName")
            assert contact.media == MessageMediaType.CONTACT
            assert contact.contact.phone_number == "+1-123-456-7890"
            assert contact.contact.first_name == "Name"
            assert contact.contact.last_name == "McName"
            ids.append(contact.id)

            dice = await app.send_dice(chat_id, "🎯")
            assert dice.media == MessageMediaType.DICE
            assert dice.dice.emoji == "🎯"
            assert 1 <= dice.dice.value <= 6
            ids.append(dice.id)

            video_note_path = tmp_path / "live_test_note.mp4"
            video_note_path.write_bytes(png_bytes())
            video_note = await app.send_video_note(
                chat_id, str(video_note_path), duration=1, length=64
            )
            assert video_note.media == MessageMediaType.VIDEO_NOTE
            assert video_note.video_note is not None
            ids.append(video_note.id)

            photo1 = tmp_path / "album1.png"
            photo2 = tmp_path / "album2.png"
            photo1.write_bytes(png_bytes())
            photo2.write_bytes(png_bytes(32, 32))
            album = await app.send_media_group(
                chat_id,
                [
                    InputMediaPhoto(str(photo1)),
                    InputMediaPhoto(str(photo2), caption="album **caption**"),
                ],
            )
            assert len(album) == 2
            assert all(isinstance(message, type(album[0])) for message in album)
            assert all(message.media == MessageMediaType.PHOTO for message in album)
            assert all(isinstance(message.photo, Photo) for message in album)
            assert album[1].caption == "album caption"
            ids.extend(message.id for message in album)

            # the generic cached-media send over a real photo file_id
            cached = await app.send_cached_media(chat_id, album[0].photo.file_id, caption="cached")
            assert cached.media == MessageMediaType.PHOTO
            assert isinstance(cached.photo, Photo)
            assert cached.caption == "cached"
            ids.append(cached.id)

            # reactions are permission-gated per chat; when the chat allows
            # them, the send must succeed and the retract must follow
            try:
                assert await app.send_reaction(chat_id, dice.id, "👍") is True
                assert await app.send_reaction(chat_id, dice.id) is True
            except errors.RPCError:
                pass

            assert await app.delete_messages(chat_id, ids) == len(ids)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_send_poll_roundtrip(tmp_path):
    """The poll tier end to end: a regular poll and a quiz, each returned
    with its typed object and the Pyrogram field mapping, plus the bound
    method."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        from oxigram.enums import PollType

        app = make_client(tmp_path, "live_poll_test")
        async with app:
            poll = await app.send_poll(chat_id, "oxigram live poll?", ["Yes", "No", "Maybe"])
            assert poll.media == MessageMediaType.POLL
            assert poll.poll is not None
            assert poll.poll.question == "oxigram live poll?"
            assert [option.text for option in poll.poll.options] == ["Yes", "No", "Maybe"]
            assert poll.poll.total_voter_count == 0
            assert poll.poll.is_anonymous is True  # the public-voters inversion
            assert poll.poll.type == PollType.REGULAR
            assert poll.text is None  # a media message

            quiz = await app.send_poll(
                chat_id,
                "oxigram live quiz?",
                ["Right", "Wrong"],
                type=PollType.QUIZ,
                correct_option_id=0,
                explanation="Because it is",
            )
            assert quiz.poll.type == PollType.QUIZ
            assert quiz.poll.explanation == "Because it is"

            # the bound method, replying to the poll we just sent
            replied = await poll.reply_poll("oxigram live poll 2?", ["A", "B"], quote=True)
            assert replied.reply_to_message_id == poll.id
            assert replied.poll is not None

            deleted = [poll.id, quiz.id, replied.id]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_get_chat(tmp_path):
    """`get_chat` end to end: the full-chat metadata of the test chat —
    whichever peer-kind path it exercises (private user, basic group,
    supergroup or channel) — with the pinned message fetched like
    Pyrogram's second get_messages call."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        from oxigram.enums import ChatType
        from oxigram.types import Message

        app = make_client(tmp_path, "live_get_chat")
        async with app:
            chat = await app.get_chat(chat_id)
            assert chat.id is not None
            assert chat.type is not None

            if chat.type in (ChatType.PRIVATE, ChatType.BOT):
                # "current name of the user for one-on-one conversations"
                assert chat.first_name
                assert chat.bio is None or isinstance(chat.bio, str)
            else:
                assert chat.title
                # the full-chat member count (None when Telegram hides it)
                assert chat.members_count is None or chat.members_count >= 1
                assert chat.description is None or isinstance(chat.description, str)
                assert chat.invite_link is None or chat.invite_link.startswith("https://t.me/")
                if chat.linked_chat is not None:
                    assert chat.linked_chat.id is not None

            assert chat.pinned_message is None or isinstance(chat.pinned_message, Message)

            # bound to the client, so the bound methods work on it
            assert chat._bound_client() is app

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_download_media(tmp_path):
    """Send, download to disk and to memory, and stream chunk by chunk."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path)
        async with app:
            photo = await app.send_photo(chat_id, png_bytes(), caption="dl test")
            assert photo.photo is not None

            # to memory: the bytes come back
            data = await app.download_media(photo, in_memory=True)
            payload = data.getvalue()
            assert isinstance(payload, (bytes, bytearray))
            assert len(payload) > 0

            # to disk: the path comes back, the file exists
            path = await app.download_media(photo, file_name=str(tmp_path / "dl" / "photo.jpg"))
            assert os.path.isfile(path)
            assert os.path.getsize(path) > 0

            # streaming: get_file yields the same bytes chunk by chunk
            file_id = photo.photo.file_id
            chunks = [chunk async for chunk in app.get_file(file_id, chunk_size=65536)]
            assert b"".join(chunks) == payload

            deleted = [photo.id]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_parse_mode_entities_roundtrip(tmp_path):
    """The dialect parser end to end: entities survive the wire and the
    edited message carries the right ones."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path)
        async with app:
            text = "**bold** __italic__ --underline-- ~~strike~~ `code` [link](https://example.com)"
            sent = await app.send_message(chat_id, text)
            assert sent.text == "bold italic underline strike code link"
            types_found = {e.type for e in sent.entities or []}
            expected = {"bold", "italic", "underline", "strikethrough", "code", "text_link"}
            assert expected <= types_found
            assert any(
                e.type == "text_link" and e.url == "https://example.com"
                for e in sent.entities or []
            )

            edited = await sent.edit_text("**still bold**")
            assert edited.text == "still bold"
            assert any(e.type == "bold" for e in edited.entities or [])

            # the strict MARKDOWN mode neutralizes user HTML
            strict = await app.send_message(chat_id, "<b>plain</b> **bold**", parse_mode="MARKDOWN")
            assert strict.text == "<b>plain</b> bold"
            assert [e.type for e in strict.entities or []] == ["bold"]

            # the entities argument overrides the parse mode
            from oxigram.types import MessageEntity

            manual = await app.send_message(
                chat_id,
                "**not parsed**",
                parse_mode="DISABLED",
                entities=[MessageEntity(type="italic", offset=0, length=4)],
            )
            assert manual.text == "**not parsed**"
            assert [e.type for e in manual.entities or []] == ["italic"]

            deleted = [sent.id, strict.id, manual.id]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_raw_invoke(tmp_path):
    """The raw-TL escape hatch end to end: a raw request serialized by the
    dynamic schema, invoked, and parsed back."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path)
        async with app:
            from oxigram.raw import functions

            # updates.getState — the cheapest RPC that exercises raw invoke
            state = await app.invoke(functions.updates.GetState())
            assert type(state).__name__ == "State"
            assert state.date > 0 and state.pts > 0

            # resolve the test chat through raw functions.contacts.resolveUsername
            if isinstance(chat_id, str):
                resolved = await app.invoke(
                    functions.contacts.ResolveUsername(username=chat_id.lstrip("@"), referer=None)
                )
                assert type(resolved).__name__ == "ResolvedPeer"
                assert resolved.users or resolved.chats

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_resolve_peer(tmp_path):
    """`resolve_peer` end to end: every id shape resolves to the right
    InputPeer, and the returned object drives a raw invoke."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path, name="live_resolve_peer")
        async with app:
            from oxigram.raw import functions, types

            # "me" is the logged-in account — no core round trip
            assert (await app.resolve_peer("me")).write() == types.InputPeerSelf().write()

            peer = await app.resolve_peer(chat_id)
            if isinstance(chat_id, int):
                if chat_id > 0:
                    assert isinstance(peer, types.InputPeerUser)
                    assert peer.user_id == chat_id
                elif chat_id <= -1000000000001:
                    assert isinstance(peer, types.InputPeerChannel)
                    assert peer.channel_id == -chat_id - 1000000000000
                else:
                    assert isinstance(peer, types.InputPeerChat)
                    assert peer.chat_id == -chat_id
            else:
                assert isinstance(
                    peer,
                    (types.InputPeerUser, types.InputPeerChat, types.InputPeerChannel),
                )

            # the object is raw-invoke shaped: send through it and clean up
            sent = await app.invoke(
                functions.messages.SendMessage(
                    peer=peer,
                    message="resolve_peer → raw invoke",
                    random_id=struct.unpack("<q", os.urandom(8))[0],
                )
            )
            # the group echo carries the message; private chats answer
            # with updateShortSentMessage, where the id is at the top
            message_id = sent.updates[0].message.id if hasattr(sent, "updates") else sent.id
            deleted = [message_id]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_get_chat_history_roundtrip(tmp_path):
    """`get_chat_history` end to end: the generator walks the messages just
    sent newest first, and `get_chat_history_count` answers."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path, name="live_history")
        async with app:
            sent = [await app.send_message(chat_id, f"oxigram history {i}") for i in (1, 2, 3)]

            # the generator, newest first: the three messages just sent
            seen = [m async for m in app.get_chat_history(chat_id, limit=3)]
            assert [m.id for m in seen] == [s.id for s in reversed(sent)]
            assert [m.text for m in seen] == [
                "oxigram history 3",
                "oxigram history 2",
                "oxigram history 1",
            ]

            # a limit below the window size stops the generator early
            short = [m async for m in app.get_chat_history(chat_id, limit=2)]
            assert [m.id for m in short] == [sent[-1].id, sent[-2].id]

            # private chats and basic groups answer without a total count
            # (the wire limitation), supergroups and channels with the real
            # one — both are Pyrogram's figure
            count = await app.get_chat_history_count(chat_id)
            assert isinstance(count, int) and count >= 1

            deleted = [s.id for s in sent]
            assert await app.delete_messages(chat_id, deleted) == len(deleted)

    asyncio.run(main())


@pytest.mark.skipif(not TEST_CHAT, reason="TELEGRAM_TEST_CHAT_ID not set")
def test_get_dialogs_roundtrip(tmp_path):
    """`get_dialogs` end to end: the dialogs page out with parsed chats and
    top messages, the dialog of the chat just written to is at the top,
    and the counts answer."""
    chat_id = int(TEST_CHAT) if TEST_CHAT.lstrip("-").isdigit() else TEST_CHAT

    async def main():
        app = make_client(tmp_path, name="live_dialogs")
        async with app:
            newest = await app.send_message(chat_id, "oxigram dialog top")

            # our chat has the newest top message, so it is in the first
            # dialogs the generator serves
            dialogs = [d async for d in app.get_dialogs(limit=10)]
            assert dialogs
            our = next((d for d in dialogs if d.chat.id == newest.chat.id), None)
            assert our is not None
            assert our.top_message is not None
            assert our.top_message.id == newest.id
            assert our.top_message.text == "oxigram dialog top"
            assert our.unread_messages_count >= 0

            # Pyrogram's figure: a one-dialog window (the wire carries no
            # count in `messages.dialogs`), or the pinned list's length
            count = await app.get_dialogs_count()
            assert isinstance(count, int) and count >= 1
            assert isinstance(await app.get_dialogs_count(pinned_only=True), int)

            await app.delete_messages(chat_id, [newest.id])

    asyncio.run(main())
