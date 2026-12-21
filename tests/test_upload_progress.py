"""Upload progress: the native upload reports from its own thread; an async
callback runs on the client's loop and a plain one in the client's
executor, and stopping the transmission makes a send return None (save_file
raises)."""

from __future__ import annotations

import asyncio

import pytest
from oxigram import Client, StopTransmission, types

SENT = {"v": 1, "id": 9, "chat": {"v": 1, "id": 5, "type": "private"}, "media": "document"}
TOTAL = 3 * 512


class Uploader:
    """A native client whose senders upload three parts from a worker
    thread while the event loop runs, as the native upload does, and fail
    like it once the reporter answers that the upload should stop."""

    def __init__(self, reply=SENT) -> None:
        self.reply = reply
        self.progress = None

    def __getattr__(self, name):
        async def upload(*args, progress=None, **kwargs):
            self.progress = progress
            if progress is None:
                return self.reply
            loop = asyncio.get_running_loop()

            def parts():
                for part in (1, 2, 3):
                    if progress(part * 512, TOTAL):
                        return False
                    # wait until the callbacks this part scheduled ran
                    asyncio.run_coroutine_threadsafe(progress.drain(), loop).result()
                return True

            if not await asyncio.to_thread(parts):
                raise RuntimeError("the upload was stopped")
            return self.reply

        return upload


def _client(reply=SENT):
    app = Client("t_progress", api_id=1, api_hash="h", workers=1)
    native = Uploader(reply)
    object.__setattr__(app, "_client", native)
    return app, native


def test_sync_and_async_callbacks_see_every_part():
    app, native = _client()
    seen = []

    def on_progress(current, total, tag):
        seen.append((tag, current, total))

    async def main():
        sent = await app.send_document(5, b"x" * TOTAL, progress=on_progress, progress_args=("a",))
        assert isinstance(sent, types.Message)

        async def on_progress_async(current, total):
            await asyncio.sleep(0)
            seen.append(("b", current, total))

        await app.send_document(5, b"x" * TOTAL, progress=on_progress_async)

    asyncio.run(main())
    assert seen == [
        ("a", 512, TOTAL),
        ("a", 1024, TOTAL),
        ("a", TOTAL, TOTAL),
        ("b", 512, TOTAL),
        ("b", 1024, TOTAL),
        ("b", TOTAL, TOTAL),
    ]
    assert native.progress is not None


def test_stop_transmission_makes_the_send_return_none():
    app, _ = _client()
    seen = []

    def on_progress(current, total):
        seen.append(current)
        app.stop_transmission()

    async def main():
        return await app.send_photo(5, b"x" * TOTAL, progress=on_progress)

    assert asyncio.run(main()) is None
    assert seen == [512]


def test_save_file_reports_and_raises_on_stop():
    from oxigram import raw

    serialized = raw.types.InputFile(id=1, parts=1, name="a", md5_checksum="").write()
    app, _ = _client(serialized)
    seen = []

    async def main():
        return await app.save_file(b"x" * TOTAL, progress=lambda c, t: seen.append(c))

    assert isinstance(asyncio.run(main()), raw.types.InputFile)
    assert seen == [512, 1024, TOTAL]

    app, _ = _client(serialized)

    def stop(current, total):
        raise StopTransmission

    async def stopped():
        await app.save_file(b"x" * TOTAL, progress=stop)

    with pytest.raises(StopTransmission):
        asyncio.run(stopped())


def test_a_failed_upload_still_raises():
    app = Client("t_progress", api_id=1, api_hash="h", workers=1)

    class Failing:
        async def send_video(self, *args, **kwargs):
            raise RuntimeError("network down")

    object.__setattr__(app, "_client", Failing())

    async def main():
        await app.send_video(5, b"x", progress=lambda c, t: None)

    with pytest.raises(RuntimeError, match="network down"):
        asyncio.run(main())


def test_plain_callbacks_run_off_the_loop_and_may_call_the_client():
    """As in Pyrogram, a plain callback runs in the client's executor: it
    may block, and calling a client method synchronously from it (a sync
    bot editing a status message) does the call instead of returning an
    un-awaited coroutine."""
    import threading

    app, _ = _client()
    seen = []

    def on_progress(current, total):
        seen.append((threading.current_thread().name, app.send_message(5, f"{current}")))

    async def main():
        app.loop = asyncio.get_running_loop()
        await app.send_document(5, b"x" * TOTAL, progress=on_progress)

    asyncio.run(main())
    assert len(seen) == 3
    for thread, status in seen:
        assert thread.startswith("Handler")
        assert isinstance(status, types.Message)
