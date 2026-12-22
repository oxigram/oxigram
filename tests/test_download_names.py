"""Where a download is saved when its sender chose the file name: always
inside the download directory, for the shims' clients too."""

from __future__ import annotations

import asyncio
import inspect
import os

import oxigram
import pyrogram
import pytest
from conftest import NativeRecorder
from oxigram.types import Document


@pytest.mark.parametrize("cls", [oxigram.Client, pyrogram.Client])
@pytest.mark.parametrize("in_memory", [False, True])
@pytest.mark.parametrize(
    ("sent", "saved"),
    [
        ("report.pdf", "report.pdf"),
        ("..notes", "..notes"),
        ("../../evil.txt", "evil.txt"),
        ("/etc/passwd", "passwd"),
        ("a/b\0.txt", "b.txt"),
        ("..", None),
        ("a/..", None),
        ("dir/", None),
        ("\0", None),
    ],
)
def test_a_download_stays_in_its_directory(tmp_path, cls, in_memory, sent, saved):
    app = cls("t_download", api_id=1, api_hash="h", workers=1)
    native = NativeRecorder(default=b"data")
    object.__setattr__(app, "_client", native)
    directory = tmp_path / "in"
    media = Document(file_id="x", file_unique_id="y", file_name=sent)

    async def download():
        result = app.download_media(media, f"{directory}/", in_memory=in_memory)
        return await result if inspect.isawaitable(result) else result

    result = asyncio.run(download())
    path = os.path.join(directory, result.name) if in_memory else result
    assert os.path.dirname(os.path.abspath(path)) == str(directory)
    if saved is None:  # a generated name
        assert os.path.basename(path).startswith("document_")
    else:
        assert os.path.basename(path) == saved
