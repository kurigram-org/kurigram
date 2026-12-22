from __future__ import annotations

import asyncio
import importlib
import mimetypes
from types import SimpleNamespace
from typing import TYPE_CHECKING, cast

import aiofiles
import aiofiles.os
import pytest

import pyrogram
from pyrogram import types, utils
from pyrogram.file_id import FileType
from pyrogram.methods.messages.download_media import DownloadMedia

if TYPE_CHECKING:
    from pathlib import Path

    from tests.unit.conftest import HeldOpen

download_media_module = importlib.import_module("pyrogram.methods.messages.download_media")


class FakeClient(DownloadMedia):
    def __init__(self, workdir: Path) -> None:
        self.workdir = workdir
        self.packet: tuple[object, ...] | None = None

    async def handle_download(self, packet: tuple[object, ...]) -> None:
        self.packet = packet

    def guess_extension(self, mime_type: str) -> str:
        return mimetypes.guess_extension(mime_type) or ""

    def rnd_id(self) -> str:
        return "test"

    def captured_packet(self) -> tuple[object, ...]:
        assert self.packet is not None
        return self.packet


@pytest.mark.parametrize(
    ("media_file_name", "expected_file_name"),
    [
        ("../outside.txt", "outside.txt"),
        (r"..\outside.txt", "outside.txt"),
        ("D:outside.txt", "outside.txt"),
    ],
)
@pytest.mark.asyncio
async def test_download_media_sanitizes_telegram_file_name(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    media_file_name: str,
    expected_file_name: str,
) -> None:
    monkeypatch.setattr(
        download_media_module.FileId,
        "decode",
        lambda _: SimpleNamespace(file_type=FileType.DOCUMENT),
    )
    client = FakeClient(tmp_path)
    media = types.Document(file_id="id", file_unique_id="unique", file_name=media_file_name)

    await cast("pyrogram.Client", client).download_media(media)
    packet = client.captured_packet()

    assert packet[1] == tmp_path / "downloads"
    assert packet[2] == expected_file_name


@pytest.mark.asyncio
async def test_download_media_replaces_dot_path_name(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        download_media_module.FileId,
        "decode",
        lambda _: SimpleNamespace(file_type=FileType.DOCUMENT),
    )
    client = FakeClient(tmp_path)
    media = types.Document(file_id="id", file_unique_id="unique", file_name="..")

    await cast("pyrogram.Client", client).download_media(media)
    packet = client.captured_packet()

    assert packet[1] == tmp_path / "downloads"
    assert packet[2] not in (".", "..")


@pytest.mark.asyncio
async def test_download_media_names_media_without_file_name_mime_type_or_size(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        download_media_module.FileId,
        "decode",
        lambda _: SimpleNamespace(file_type=FileType.ANIMATION),
    )
    client = FakeClient(tmp_path)
    media = types.Animation(
        file_id="id",
        file_unique_id="unique",
        width=1,
        height=1,
        duration=1,
    )

    await cast("pyrogram.Client", client).download_media(media)
    packet = client.captured_packet()

    assert str(packet[2]).startswith("animation_")
    assert str(packet[2]).endswith("_test.mp4")
    assert packet[4] == 0


@pytest.mark.asyncio
async def test_a_stripped_thumbnail_is_written_into_a_directory_that_does_not_exist_yet(
    tmp_path: Path,
) -> None:
    # The layout of a stripped thumbnail: a `0x01` tag, the height and width, then the JPEG body.
    data: bytes = b"\x01\x08\x08" + b"\x00" * 16
    client = FakeClient(tmp_path)

    file_path = await cast("pyrogram.Client", client).download_media(
        types.StrippedThumbnail(data=data),
        file_name="nested/deeper/thumb.jpg",
    )

    assert file_path == str(tmp_path / "nested" / "deeper" / "thumb.jpg")

    async with aiofiles.open(file_path, "rb") as written:
        assert await written.read() == bytes(utils.expand_inline_bytes(data))


@pytest.mark.asyncio
async def test_a_stripped_thumbnail_cancelled_while_its_file_opens_leaves_nothing(
    tmp_path: Path,
    held_open: HeldOpen,
) -> None:
    client = FakeClient(tmp_path)
    download = cast("pyrogram.Client", client).download_media(
        types.StrippedThumbnail(data=b"\x01\x08\x08" + b"\x00" * 16),
        file_name="thumb.jpg",
    )

    task = asyncio.create_task(download)
    await asyncio.to_thread(held_open.opened.wait)

    task.cancel()
    held_open.release.set()
    await asyncio.wait([task])

    assert task.cancelled()
    assert [file.closed for file in held_open.files] == [True]
    assert await aiofiles.os.listdir(tmp_path / "downloads") == []
