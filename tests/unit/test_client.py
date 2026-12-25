#  Kurigram - Telegram MTProto API Client Library for Python
#
#  Copyright (C) 2017-present Dan <https://github.com/delivrance>
#  Copyright (C) 2024-present KurimuzonAkuma <https://github.com/KurimuzonAkuma>
#
#  This file is part of Kurigram.
#
#  Kurigram is free software: you can redistribute it and/or modify
#  it under the terms of the GNU Lesser General Public License as published
#  by the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  Kurigram is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
#  GNU Lesser General Public License for more details.
#
#  You should have received a copy of the GNU Lesser General Public License
#  along with Kurigram. If not, see <https://www.gnu.org/licenses/>.

"""What `Client` does without a network: plugin loading, the download path and proxy assignment.

`load_plugins()` reads a plugin package without tripping over what else lives in it.
A plugin module is ordinary user code, so anything at all can sit beside the decorated
functions: a database handle, a client object, a lazily built proxy.

`handle_download` and `get_file` run their real chunk loop against a stubbed media
session, so what a progress callback raises provably ends the transfer.
"""

from __future__ import annotations as _annotations

import asyncio
import errno
import logging
from contextlib import aclosing
from io import BytesIO
from typing import TYPE_CHECKING, Final, Protocol

import aiofiles
import aiofiles.os
import pytest
from aiofiles.threadpool.binary import AsyncBufferedIOBase

import pyrogram.client
from pyrogram import Client, StopTransmission, filters
from pyrogram.client import _plugin_handlers
from pyrogram.connection.proxy import HTTPProxy, SOCKS5Proxy
from pyrogram.errors import IncompleteDownload
from pyrogram.file_id import FileId, FileType
from pyrogram.handlers import MessageHandler
from tests.unit.downloads import Downloader, MediaSession, file_part

if TYPE_CHECKING:
    from pathlib import Path

    from pyrogram.connection.proxy import Proxy, ProxyDict
    from tests.unit.conftest import HeldOpen

_PLUGIN_SOURCE: Final[str] = """
from pyrogram import Client


class AnyAttribute:
    # Answers every attribute with another instance, the way a PyMongo collection does.

    def __getattr__(self, name):
        return AnyAttribute()


collection = AnyAttribute()


@Client.on_message()
async def greet(client, message):
    pass
"""


_KEYWORD_PLUGIN_SOURCE: Final[str] = """
from pyrogram import Client, filters


@Client.on_message(filters=filters.text, group=1)
async def greet(client, message):
    pass
"""

_REFUSED_PLUGIN_SOURCE: Final[str] = """
async def greet(client, message):
    pass


greet.handlers = [("not a handler", 0)]
"""


class PluginWriter(Protocol):
    def __call__(self, package: str, *, source: str) -> str: ...


@pytest.fixture
def write_plugin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> PluginWriter:
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))

    # Each test needs a package of its own: `import_module` caches by name, so a second
    #  package sharing a name resolves to the first one's files.
    def _write(package: str, *, source: str) -> str:
        root: Path = tmp_path / package
        root.mkdir()
        (root / "handlers.py").write_text(source, encoding="utf-8")

        return package

    return _write


def _plugin_client(root: str) -> Client:
    client = Client(
        name="plugin_probe",
        in_memory=True,
    )
    client.plugins = {"root": root, "enabled": True}

    return client


def test_load_plugins_reads_past_an_attribute_proxy(write_plugin: PluginWriter) -> None:
    client = _plugin_client(write_plugin("proxy_plugins", source=_PLUGIN_SOURCE))

    client.load_plugins()

    registered = [
        handler
        for group in client.dispatcher.groups.values()
        for handler in group
        if isinstance(handler, MessageHandler)
    ]

    assert len(registered) == 1


def test_plugin_handlers_ignores_what_is_not_a_pair_list() -> None:
    class AnyAttribute:
        def __getattr__(self, name: str) -> AnyAttribute:
            return AnyAttribute()

    def undecorated() -> None:
        pass

    def decorated() -> None:
        pass

    decorated.handlers = [(MessageHandler(decorated), 0)]

    assert _plugin_handlers(AnyAttribute()) is None
    assert _plugin_handlers(undecorated) is None
    assert _plugin_handlers(decorated) == decorated.handlers


def test_load_plugins_registers_a_handler_declared_by_keyword(
    write_plugin: PluginWriter,
) -> None:
    client = _plugin_client(write_plugin("keyword_plugins", source=_KEYWORD_PLUGIN_SOURCE))

    client.load_plugins()

    (handler,) = client.dispatcher.groups[1]

    assert isinstance(handler, MessageHandler)
    assert handler.filters is filters.text


def test_load_plugins_reports_the_pair_it_refuses(
    write_plugin: PluginWriter,
    caplog: pytest.LogCaptureFixture,
) -> None:
    client = _plugin_client(write_plugin("refused_plugins", source=_REFUSED_PLUGIN_SOURCE))

    with caplog.at_level(logging.WARNING, logger="pyrogram.client"):
        client.load_plugins()

    assert client.dispatcher.groups == {}
    assert "greet" in caplog.text


def _proxy_client(*, proxy: str | ProxyDict | Proxy | None = None) -> Client:
    return Client(
        name="proxy_probe",
        in_memory=True,
        proxy=proxy,
    )


@pytest.mark.parametrize(
    ("proxy", "expected"),
    [
        pytest.param(
            "socks5://username:changeme@11.22.33.44:1234",
            SOCKS5Proxy(
                hostname="11.22.33.44",
                port=1234,
                username="username",
                password="changeme",
            ),
            id="url",
        ),
        pytest.param(
            {"scheme": "socks5", "hostname": "11.22.33.44", "port": 1234},
            SOCKS5Proxy(
                hostname="11.22.33.44",
                port=1234,
            ),
            id="dict",
        ),
        pytest.param(
            HTTPProxy(
                hostname="11.22.33.44",
                port=8080,
            ),
            HTTPProxy(
                hostname="11.22.33.44",
                port=8080,
            ),
            id="dataclass",
        ),
        pytest.param(None, None, id="none"),
    ],
)
def test_a_proxy_assigned_after_construction_is_normalized_like_the_constructor_argument(
    proxy: str | ProxyDict | Proxy | None,
    *,
    expected: Proxy | None,
) -> None:
    assigned = _proxy_client()
    assigned.proxy = proxy

    constructed = _proxy_client(proxy=proxy)

    assert assigned.proxy == expected
    assert constructed.proxy == expected


def test_an_invalid_proxy_is_refused_at_the_assignment() -> None:
    client = _proxy_client()

    with pytest.raises(ValueError, match="unknown proxy scheme"):
        client.proxy = {"scheme": "quic", "hostname": "11.22.33.44", "port": 443}


_CHUNK_SIZE: Final[int] = 1024 * 1024

# Three full chunks and a half, so the loop only ends early if something ends it.
_PAYLOAD_SIZE: Final[int] = 3 * _CHUNK_SIZE + _CHUNK_SIZE // 2


def _document_file_id() -> FileId:
    return FileId(
        file_type=FileType.DOCUMENT,
        dc_id=2,
        media_id=1,
        access_hash=1,
        file_reference=b"ref",
    )


async def test_a_download_reports_progress_in_bytes_and_lands_on_disk(tmp_path: Path) -> None:
    payload: bytes = b"x" * _PAYLOAD_SIZE
    reported: list[int] = []

    async def progress(current: int, total: int) -> None:
        reported.append(current)

    packet = (_document_file_id(), str(tmp_path), "whole.bin", False, _PAYLOAD_SIZE, progress, ())

    file_path = await Downloader(payload).handle_download(packet)

    assert file_path is not None

    async with aiofiles.open(file_path, "rb") as downloaded:
        assert await downloaded.read() == payload

    assert reported == [_CHUNK_SIZE, 2 * _CHUNK_SIZE, 3 * _CHUNK_SIZE, _PAYLOAD_SIZE]


async def test_a_download_creates_the_directories_it_lands_in(tmp_path: Path) -> None:
    payload: bytes = b"x" * _PAYLOAD_SIZE
    directory: Path = tmp_path / "nested" / "deeper"
    packet = (_document_file_id(), str(directory), "file.bin", False, _PAYLOAD_SIZE, None, ())

    file_path = await Downloader(payload).handle_download(packet)

    assert file_path == str(directory / "file.bin")

    async with aiofiles.open(file_path, "rb") as downloaded:
        assert await downloaded.read() == payload


async def test_an_in_memory_download_returns_a_named_buffer_and_writes_nothing(
    tmp_path: Path,
) -> None:
    payload: bytes = b"x" * _PAYLOAD_SIZE
    packet = (_document_file_id(), str(tmp_path), "memory.bin", True, _PAYLOAD_SIZE, None, ())

    memory_file = await Downloader(payload).handle_download(packet)

    assert isinstance(memory_file, BytesIO)
    assert memory_file.name == "memory.bin"
    assert memory_file.getvalue() == payload
    assert await aiofiles.os.listdir(tmp_path) == []


@pytest.mark.parametrize(
    "in_memory",
    [
        pytest.param(False, id="on-disk"),
        pytest.param(True, id="in-memory"),
    ],
)
@pytest.mark.parametrize(
    "asynchronous",
    [
        pytest.param(True, id="async-callback"),
        pytest.param(False, id="sync-callback-via-executor"),
    ],
)
async def test_stop_transmission_from_a_progress_callback_ends_a_download(
    tmp_path: Path,
    *,
    asynchronous: bool,
    in_memory: bool,
) -> None:
    calls: list[int] = []

    def cancel_on_second_chunk(current: int, total: int) -> None:
        calls.append(current)

        if len(calls) == 2:
            raise StopTransmission

    async def asynchronous_cancel(current: int, total: int) -> None:
        cancel_on_second_chunk(current, total)

    progress = asynchronous_cancel if asynchronous else cancel_on_second_chunk
    packet = (
        _document_file_id(),
        str(tmp_path),
        "stopped.bin",
        in_memory,
        _PAYLOAD_SIZE,
        progress,
        (),
    )

    result = await Downloader(b"x" * _PAYLOAD_SIZE).handle_download(packet)

    assert result is None
    assert calls == [_CHUNK_SIZE, 2 * _CHUNK_SIZE]

    # The `.temp` file is deleted with the abort, so nothing at all is left behind.
    assert await aiofiles.os.listdir(tmp_path) == []


async def test_a_download_cancelled_twice_still_deletes_its_temp_file(tmp_path: Path) -> None:
    hanging = asyncio.Event()

    async def hang(
        current: int,
        total: int,
    ) -> None:
        hanging.set()
        await asyncio.Event().wait()

    packet = (_document_file_id(), str(tmp_path), "f.bin", False, _PAYLOAD_SIZE, hang, ())
    task = asyncio.create_task(Downloader(b"x" * _PAYLOAD_SIZE).handle_download(packet))
    await hanging.wait()

    # The second cancel lands while the cleanup closes the file in a worker thread.
    task.cancel()
    await asyncio.sleep(0)
    task.cancel()
    await asyncio.wait([task])

    assert task.cancelled()
    assert await aiofiles.os.listdir(tmp_path) == []


async def test_a_download_cancelled_while_closing_its_finished_file_leaves_nothing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closing = asyncio.Event()
    real_close = AsyncBufferedIOBase.close

    async def close_that_hangs_once(self: AsyncBufferedIOBase) -> None:
        if not closing.is_set():
            closing.set()
            await asyncio.Event().wait()

        await real_close(self)

    monkeypatch.setattr(AsyncBufferedIOBase, "close", close_that_hangs_once)
    packet = (_document_file_id(), str(tmp_path), "f.bin", False, _PAYLOAD_SIZE, None, ())
    task = asyncio.create_task(Downloader(b"x" * _PAYLOAD_SIZE).handle_download(packet))
    await closing.wait()

    task.cancel()
    await asyncio.wait([task])

    assert task.cancelled()
    assert await aiofiles.os.listdir(tmp_path) == []


async def test_a_download_cancelled_while_its_temp_file_opens_leaves_nothing(
    tmp_path: Path,
    held_open: HeldOpen,
) -> None:
    packet = (_document_file_id(), str(tmp_path), "f.bin", False, _PAYLOAD_SIZE, None, ())
    task = asyncio.create_task(Downloader(b"x" * _PAYLOAD_SIZE).handle_download(packet))
    await asyncio.to_thread(held_open.opened.wait)

    task.cancel()
    held_open.release.set()
    await asyncio.wait([task])

    assert task.cancelled()
    assert [file.closed for file in held_open.files] == [True]
    assert await aiofiles.os.listdir(tmp_path) == []


def _downloader_ending_at(received: int) -> Downloader:
    payload: bytes = b"x" * _PAYLOAD_SIZE

    # The chunk holding byte `received` comes back cut there, and a short chunk ends
    #  the loop like the last one does.
    offset: int = received - received % _CHUNK_SIZE

    return Downloader(payload, {offset: file_part(payload[offset:received])})


@pytest.mark.parametrize(
    "received",
    [
        pytest.param(_CHUNK_SIZE + _CHUNK_SIZE // 2, id="half-a-chunk-mid-file"),
        pytest.param(_PAYLOAD_SIZE - 1, id="one-byte-at-the-end"),
    ],
)
async def test_a_download_shorter_than_its_known_size_fails(
    tmp_path: Path,
    *,
    received: int,
) -> None:
    packet = (_document_file_id(), str(tmp_path), "short.bin", False, _PAYLOAD_SIZE, None, ())

    with pytest.raises(IncompleteDownload, match=f"after {received} of") as caught:
        await _downloader_ending_at(received).handle_download(packet)

    assert (caught.value.received, caught.value.expected) == (received, _PAYLOAD_SIZE)

    assert await aiofiles.os.listdir(tmp_path) == []


async def test_an_in_memory_download_shorter_than_its_known_size_fails(tmp_path: Path) -> None:
    packet = (_document_file_id(), str(tmp_path), "short.bin", True, _PAYLOAD_SIZE, None, ())

    with pytest.raises(IncompleteDownload):
        await _downloader_ending_at(_CHUNK_SIZE // 2).handle_download(packet)


async def test_a_download_of_unknown_size_is_not_checked_against_one(tmp_path: Path) -> None:
    # A bare file id string carries no size, so `download_media()` passes 0.
    packet = (_document_file_id(), str(tmp_path), "unknown.bin", False, 0, None, ())

    file_path = await Downloader(b"x" * _PAYLOAD_SIZE).handle_download(packet)

    assert file_path is not None
    assert await aiofiles.os.path.getsize(file_path) == _PAYLOAD_SIZE


@pytest.mark.parametrize("close_early", [False, True])
async def test_download_prefetches_in_parallel_and_yields_in_order(
    monkeypatch: pytest.MonkeyPatch, *, close_early: bool
) -> None:
    first = b"a" * _CHUNK_SIZE
    second = b"b" * _CHUNK_SIZE
    third = b"c"
    payload = first + second + third
    release_second = asyncio.Event()
    second_started = asyncio.Event()
    second_cancelled = asyncio.Event()
    third_received = asyncio.Event()
    invoke = MediaSession.invoke

    async def delayed_invoke(self, query, *, sleep_threshold):
        if query.offset == _CHUNK_SIZE:
            second_started.set()
            try:
                await release_second.wait()
            except asyncio.CancelledError:
                second_cancelled.set()
                raise

        result = await invoke(self, query, sleep_threshold=sleep_threshold)
        if query.offset == 2 * _CHUNK_SIZE:
            third_received.set()
        return result

    monkeypatch.setattr(MediaSession, "invoke", delayed_invoke)
    downloader = Downloader(payload)

    async with aclosing(downloader.get_file(_document_file_id(), len(payload))) as chunks:
        assert await anext(chunks) == first
        await asyncio.wait_for(third_received.wait(), timeout=1)
        assert second_started.is_set()

        if not close_early:
            release_second.set()
            assert [chunk async for chunk in chunks] == [second, third]

    assert second_cancelled.is_set() == close_early
    assert not downloader.get_file_semaphore.locked()


class FullDisk:
    """An in-memory download buffer that refuses every write."""

    def write(self, data: bytes) -> int:
        raise OSError(errno.ENOSPC, "No space left on device")


async def test_a_failed_write_releases_the_download_slot_at_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(pyrogram.client, "BytesIO", FullDisk)
    downloader = Downloader(b"x" * _PAYLOAD_SIZE)
    packet = (_document_file_id(), "", "file", True, _PAYLOAD_SIZE, None, ())

    with pytest.raises(OSError, match="No space left"):
        await downloader.handle_download(packet)

    assert not downloader.get_file_semaphore.locked()


async def _refuse_write(self: AsyncBufferedIOBase, data: bytes) -> int:
    raise OSError(errno.ENOSPC, "No space left on device")


async def test_a_failed_disk_write_raises_and_leaves_nothing(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(AsyncBufferedIOBase, "write", _refuse_write)
    packet = (_document_file_id(), str(tmp_path), "file.bin", False, _PAYLOAD_SIZE, None, ())

    with pytest.raises(OSError, match="No space left"):
        await Downloader(b"x" * _PAYLOAD_SIZE).handle_download(packet)

    assert await aiofiles.os.listdir(tmp_path) == []
