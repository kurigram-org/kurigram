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
from pathlib import Path
from typing import TYPE_CHECKING, Final, NoReturn, Protocol
from unittest.mock import AsyncMock, Mock

import pytest

import pyrogram.client
from pyrogram import Client, StopTransmission, filters, raw
from pyrogram.client import _check_cdn_chunk, _plugin_handlers
from pyrogram.crypto import rsa
from pyrogram.connection.proxy import HTTPProxy, SOCKS5Proxy
from pyrogram.errors import (
    CDNFileHashMismatch,
    FloodWait,
    IncompleteDownload,
    UnknownConstructorError,
)
from pyrogram.file_id import FileId, FileType
from pyrogram.handlers import MessageHandler
from tests.unit.cdn import (
    CDN_203_FINGERPRINT,
    CDN_203_PEM,
    CDN_HASH_PART,
    CdnNetwork,
    cdn_config_with_203,
)
from tests.unit.downloads import Downloader, MediaSession, file_part

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Sequence

    from pyrogram.connection.proxy import Proxy, ProxyDict
    from pyrogram.raw.core import TLObject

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

# The supergroup the update batches of the difference tests come from.
_CHANNEL_ID: Final[int] = 123

# No layer defines it.
_UNKNOWN_CONSTRUCTOR: Final[int] = 0x12345678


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


class FailingInvoke:
    """`Client.invoke` that records every query and answers each with one error."""

    def __init__(self, error: Exception) -> None:
        self._error = error
        self._queries: list[TLObject] = []

    @property
    def queries(self) -> Sequence[TLObject]:
        return self._queries

    async def __call__(self, query: TLObject) -> NoReturn:
        self._queries.append(query)

        raise self._error


@pytest.fixture
async def receiving_client(monkeypatch: pytest.MonkeyPatch) -> AsyncGenerator[Client]:
    client = Client(
        name="updates_probe",
        in_memory=True,
    )

    await client.storage.open()

    # `resolve_peer()` refuses a client that is not connected, and the dispatcher's gate is
    #  opened by `Dispatcher.start()`; without it `enqueue()` drops every update.
    monkeypatch.setattr(client, "is_connected", True)
    monkeypatch.setattr(client.dispatcher, "_accepting_updates", True)

    yield client

    await client.storage.close()


def _queued_updates(client: Client) -> list[raw.base.Update]:
    queue = client.dispatcher.updates_queue
    updates: list[raw.base.Update] = []

    while not queue.empty():
        entry = queue.get_nowait()
        assert entry is not None

        updates.append(entry[0])

    return updates


def _channel_message() -> raw.types.UpdateNewChannelMessage:
    return raw.types.UpdateNewChannelMessage(
        message=raw.types.Message(
            id=10,
            peer_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
            date=100,
            message="test",
        ),
        pts=2,
        pts_count=1,
    )


def _batch_with_a_min_user(updates: list[raw.base.Update]) -> raw.types.Updates:
    # A `min` user makes `handle_updates()` ask for the channel difference.
    return raw.types.Updates(
        updates=updates,
        users=[
            raw.types.User(
                id=1,
                min=True,
            ),
        ],
        chats=[
            raw.types.Channel(
                id=_CHANNEL_ID,
                title="channel",
                photo=raw.types.ChatPhotoEmpty(),
                date=100,
                access_hash=456,
            ),
        ],
        date=100,
        seq=0,
    )


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(OSError(errno.ECONNRESET, "Connection reset by peer"), id="os-error"),
        pytest.param(
            UnknownConstructorError(
                _UNKNOWN_CONSTRUCTOR,
                request_ids=[],
            ),
            id="unknown-constructor",
        ),
    ],
)
async def test_a_failed_channel_difference_still_dispatches_the_batch(
    receiving_client: Client,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    *,
    error: Exception,
) -> None:
    caplog.set_level(logging.DEBUG, logger="pyrogram.client")
    invoke = FailingInvoke(error)
    monkeypatch.setattr(receiving_client, "invoke", invoke)

    channel_message = _channel_message()
    typing = raw.types.UpdateUserTyping(
        user_id=1,
        action=raw.types.SendMessageTypingAction(),
    )

    # Before: the error escaped and neither update was queued.
    await receiving_client.handle_updates(_batch_with_a_min_user([channel_message, typing]))

    assert [type(query) for query in invoke.queries] == [
        raw.functions.updates.GetChannelDifference,
    ]

    assert _queued_updates(receiving_client) == [channel_message, typing]
    assert caplog.record_tuples == [
        (
            "pyrogram.client",
            logging.DEBUG,
            f"[updates_probe] Skipping channel difference sync: {error}",
        ),
    ]


async def test_a_flood_wait_on_the_channel_difference_is_raised(
    receiving_client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(receiving_client, "invoke", FailingInvoke(FloodWait(5)))

    with pytest.raises(FloodWait):
        await receiving_client.handle_updates(_batch_with_a_min_user([_channel_message()]))


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(FloodWait(5), id="rpc-error"),
        pytest.param(TimeoutError("Request timed out"), id="timeout"),
        pytest.param(OSError(errno.ECONNRESET, "Connection reset by peer"), id="os-error"),
        pytest.param(
            UnknownConstructorError(
                _UNKNOWN_CONSTRUCTOR,
                request_ids=[],
            ),
            id="unknown-constructor",
        ),
    ],
)
@pytest.mark.parametrize(
    "short_update",
    [
        pytest.param(
            raw.types.UpdateShortMessage(
                id=10,
                user_id=1,
                message="test",
                pts=2,
                pts_count=1,
                date=100,
            ),
            id="short-message",
        ),
        pytest.param(
            raw.types.UpdateShortChatMessage(
                id=10,
                from_id=1,
                chat_id=2,
                message="test",
                pts=2,
                pts_count=1,
                date=100,
            ),
            id="short-chat-message",
        ),
    ],
)
async def test_a_failed_difference_for_a_short_message_is_logged_not_raised(
    receiving_client: Client,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    *,
    error: Exception,
    short_update: raw.types.UpdateShortMessage | raw.types.UpdateShortChatMessage,
) -> None:
    invoke = FailingInvoke(error)
    monkeypatch.setattr(receiving_client, "invoke", invoke)

    # Before: the error escaped `handle_updates()` as an unretrieved task exception.
    await receiving_client.handle_updates(short_update)

    assert [type(query) for query in invoke.queries] == [raw.functions.updates.GetDifference]
    assert _queued_updates(receiving_client) == []
    assert caplog.record_tuples == [
        (
            "pyrogram.client",
            logging.WARNING,
            f"[updates_probe] Difference sync failed for short message: {error}",
        ),
    ]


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
    assert Path(file_path).read_bytes() == payload
    assert reported == [_CHUNK_SIZE, 2 * _CHUNK_SIZE, 3 * _CHUNK_SIZE, _PAYLOAD_SIZE]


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
) -> None:
    calls: list[int] = []

    def cancel_on_second_chunk(current: int, total: int) -> None:
        calls.append(current)

        if len(calls) == 2:
            raise StopTransmission

    async def asynchronous_cancel(current: int, total: int) -> None:
        cancel_on_second_chunk(current, total)

    progress = asynchronous_cancel if asynchronous else cancel_on_second_chunk
    packet = (_document_file_id(), str(tmp_path), "stopped.bin", False, _PAYLOAD_SIZE, progress, ())

    result = await Downloader(b"x" * _PAYLOAD_SIZE).handle_download(packet)

    assert result is None
    assert calls == [_CHUNK_SIZE, 2 * _CHUNK_SIZE]

    # The `.temp` file is deleted with the abort, so nothing at all is left behind.
    assert list(tmp_path.iterdir()) == []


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

    assert list(tmp_path.iterdir()) == []


async def test_an_in_memory_download_shorter_than_its_known_size_fails(tmp_path: Path) -> None:
    packet = (_document_file_id(), str(tmp_path), "short.bin", True, _PAYLOAD_SIZE, None, ())

    with pytest.raises(IncompleteDownload):
        await _downloader_ending_at(_CHUNK_SIZE // 2).handle_download(packet)


async def test_a_download_of_unknown_size_is_not_checked_against_one(tmp_path: Path) -> None:
    # A bare file id string carries no size, so `download_media()` passes 0.
    packet = (_document_file_id(), str(tmp_path), "unknown.bin", False, 0, None, ())

    file_path = await Downloader(b"x" * _PAYLOAD_SIZE).handle_download(packet)

    assert file_path is not None
    assert Path(file_path).stat().st_size == _PAYLOAD_SIZE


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


async def test_connect_uses_initial_salt_only_for_a_fresh_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = Client("salt_probe", api_id=1, api_hash="test", in_memory=True)
    auth = Mock(return_value=Mock(create=AsyncMock(return_value=bytes(256)), server_salt=-42))
    monkeypatch.setattr(pyrogram.client, "Auth", auth)
    salts = []

    async def start(session: pyrogram.client.Session) -> None:
        salts.append(session.salt)

    monkeypatch.setattr(pyrogram.client.Session, "start", start)
    try:
        await client.connect()
        await client.storage.user_id(1)
        await client.storage.is_bot(False)
        client.is_connected = False
        monkeypatch.setattr(client.storage, "open", AsyncMock())
        await client.connect()
        assert salts == [-42, 0]
        auth.assert_called_once()
    finally:
        await client.storage.close()


@pytest.mark.parametrize("is_cdn", [False, True])
async def test_get_session_opens_a_cdn_session_without_authorization(
    monkeypatch: pytest.MonkeyPatch,
    is_cdn: bool,
) -> None:
    auth = Mock(return_value=Mock(create=AsyncMock(return_value=bytes(256)), server_salt=-73))
    session = Mock(return_value=AsyncMock())
    monkeypatch.setattr(pyrogram.client, "Auth", auth)
    monkeypatch.setattr(pyrogram.client, "Session", session)
    monkeypatch.setattr(rsa, "server_public_keys", {})
    client = Client(
        name="cdn_probe",
        in_memory=True,
    )

    # The export answer is any object: the patched `Session` takes the import unread.
    client.invoke = AsyncMock(return_value=cdn_config_with_203()) if is_cdn else AsyncMock()

    await client.storage.open()

    try:
        await client.storage.dc_id(2)
        await client.storage.test_mode(False)
        await client.get_session(
            203,
            is_cdn=is_cdn,
            server_address="127.0.0.1",
            port=443,
            temporary=True,
        )
    finally:
        await client.storage.close()

    sent = [type(call.args[0]).__name__ for call in client.invoke.await_args_list]
    assert session.return_value.salt == -73
    assert auth.call_args.kwargs == {"is_cdn": is_cdn}
    assert session.call_args.kwargs == {"is_media": False, "is_cdn": is_cdn}
    assert sent == (["GetCdnConfig"] if is_cdn else ["ExportAuthorization"])
    assert list(rsa.server_public_keys) == ([CDN_203_FINGERPRINT] if is_cdn else [])


async def test_every_cdn_key_load_asks_telegram_again(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(rsa, "server_public_keys", {})
    client = Client(
        name="cdn_keys",
        in_memory=True,
    )

    client.invoke = AsyncMock(return_value=cdn_config_with_203())

    await client.load_cdn_public_keys()
    await client.load_cdn_public_keys()

    assert client.invoke.await_count == 2
    assert rsa.server_public_keys == {CDN_203_FINGERPRINT: rsa.public_key_from_pem(CDN_203_PEM)}


def _redirect_to_cdn_203(
    dc_id: int,
    *,
    is_media: bool = False,
    is_cdn: bool = False,
    temporary: bool = False,
) -> AsyncMock:
    opened = AsyncMock()
    redirect = raw.types.upload.FileCdnRedirect(
        dc_id=203,
        file_token=b"token",
        encryption_key=bytes(32),
        encryption_iv=bytes(16),
        file_hashes=[],
    )

    opened.invoke.side_effect = ConnectionError("CDN reached") if is_cdn else [redirect]
    return opened


async def test_a_cdn_redirect_opens_the_session_on_the_cdn_dc() -> None:
    downloader = Downloader(b"")
    downloader.get_session = AsyncMock(side_effect=_redirect_to_cdn_203)

    with pytest.raises(ConnectionError, match="CDN reached"):
        async with aclosing(downloader.get_file(_document_file_id(), 1)) as chunks:
            await anext(chunks)

    opened = [
        (call.args[0], call.kwargs.get("is_cdn", False))
        for call in downloader.get_session.await_args_list
    ]

    assert opened == [(2, False), (203, True)]


async def test_a_file_comes_through_a_cdn_redirect_decrypted_and_whole() -> None:
    payload: bytes = bytes(range(256)) * (_CHUNK_SIZE // 256 + 16)
    network = CdnNetwork(payload)
    downloader = Downloader(b"")
    downloader.get_session = network.get_session

    async with aclosing(downloader.get_file(_document_file_id(), len(payload))) as chunks:
        downloaded = b"".join([chunk async for chunk in chunks])

    assert downloaded == payload
    assert [request.cdn_supported for request in network.file_requests] == [True]
    assert network.hash_requests == 1


async def test_a_cdn_chunk_that_fails_its_hash_is_refused() -> None:
    network = CdnNetwork(
        b"x" * 2 * CDN_HASH_PART,
        corrupt=True,
    )

    downloader = Downloader(b"")
    downloader.get_session = network.get_session

    with pytest.raises(CDNFileHashMismatch):
        async with aclosing(downloader.get_file(_document_file_id(), 2 * CDN_HASH_PART)) as chunks:
            await anext(chunks)


async def test_only_the_first_request_of_a_download_asks_for_a_cdn() -> None:
    payload: bytes = b"x" * _PAYLOAD_SIZE
    downloader = Downloader(payload)
    media_session = MediaSession(payload)
    spy = AsyncMock(side_effect=media_session.invoke)
    downloader.get_session = AsyncMock(return_value=Mock(invoke=spy))

    async with aclosing(downloader.get_file(_document_file_id(), len(payload))) as chunks:
        downloaded = b"".join([chunk async for chunk in chunks])

    flags = [call.args[0].cdn_supported for call in spy.await_args_list]

    assert downloaded == payload
    assert flags == [True, False, False, False]


async def test_a_cdn_part_with_no_hash_yet_is_checked_after_asking_for_it() -> None:
    payload: bytes = bytes(range(256)) * 1600
    network = CdnNetwork(
        payload,
        hashes_per_answer=1,
    )

    downloader = Downloader(b"")
    downloader.get_session = network.get_session

    async with aclosing(downloader.get_file(_document_file_id(), len(payload))) as chunks:
        downloaded = b"".join([chunk async for chunk in chunks])

    assert downloaded == payload
    assert network.hash_requests == 3


async def test_a_corrupt_cdn_part_is_refused_when_its_hash_came_late() -> None:
    network = CdnNetwork(
        b"x" * 2 * CDN_HASH_PART,
        corrupt=True,
        hashes_per_answer=1,
    )

    downloader = Downloader(b"")
    downloader.get_session = network.get_session

    with pytest.raises(CDNFileHashMismatch):
        async with aclosing(downloader.get_file(_document_file_id(), 2 * CDN_HASH_PART)) as chunks:
            await anext(chunks)


async def test_a_cdn_that_drops_the_file_token_hands_the_rest_to_the_file_dc() -> None:
    # 251 does not divide 1 MiB, so a chunk fetched from the wrong offset differs.
    payload: bytes = bytes(index % 251 for index in range(_PAYLOAD_SIZE))
    network = CdnNetwork(
        payload,
        token_invalid_at=_CHUNK_SIZE,
    )

    downloader = Downloader(b"")
    downloader.get_session = network.get_session

    # An unknown size and a limit of three chunks: nothing past the third is asked for.
    async with aclosing(downloader.get_file(_document_file_id(), 0, 3)) as chunks:
        downloaded = b"".join([chunk async for chunk in chunks])

    requests = [(request.offset, request.cdn_supported) for request in network.file_requests]

    assert downloaded == payload[: 3 * _CHUNK_SIZE]
    assert requests == [(0, True), (_CHUNK_SIZE, False), (2 * _CHUNK_SIZE, False)]


async def test_a_cdn_reupload_feeds_the_hashes_it_returns() -> None:
    payload: bytes = bytes(range(256)) * 16
    network = CdnNetwork(
        payload,
        reupload_first=True,
    )

    downloader = Downloader(b"")
    downloader.get_session = network.get_session

    async with aclosing(downloader.get_file(_document_file_id(), len(payload))) as chunks:
        downloaded = b"".join([chunk async for chunk in chunks])

    assert downloaded == payload
    assert network.hash_requests == 0


async def test_a_stale_cdn_request_token_hands_the_rest_to_the_file_dc() -> None:
    payload: bytes = bytes(range(256)) * 16
    network = CdnNetwork(
        payload,
        stale_request_token=True,
    )

    downloader = Downloader(b"")
    downloader.get_session = network.get_session

    async with aclosing(downloader.get_file(_document_file_id(), len(payload))) as chunks:
        downloaded = b"".join([chunk async for chunk in chunks])

    flags = [request.cdn_supported for request in network.file_requests]

    assert downloaded == payload
    assert flags == [True, False]


async def test_a_file_dc_that_drops_the_token_for_cdn_hashes_hands_it_the_rest() -> None:
    payload: bytes = bytes(range(256)) * (2 * CDN_HASH_PART // 256)
    network = CdnNetwork(
        payload,
        hashes_per_answer=1,
        hash_token_invalid=True,
    )

    downloader = Downloader(b"")
    downloader.get_session = network.get_session

    async with aclosing(downloader.get_file(_document_file_id(), len(payload))) as chunks:
        downloaded = b"".join([chunk async for chunk in chunks])

    flags = [request.cdn_supported for request in network.file_requests]

    assert downloaded == payload
    assert flags == [True, False]


async def test_a_cdn_download_stops_at_its_limit() -> None:
    payload: bytes = bytes(range(256)) * (_CHUNK_SIZE // 256 + 16)
    network = CdnNetwork(payload)

    downloader = Downloader(b"")
    downloader.get_session = network.get_session

    async with aclosing(downloader.get_file(_document_file_id(), len(payload), 1)) as chunks:
        downloaded = b"".join([chunk async for chunk in chunks])

    assert downloaded == payload[:_CHUNK_SIZE]


async def test_a_cdn_part_the_file_dc_has_no_hash_for_is_refused() -> None:
    with pytest.raises(CDNFileHashMismatch, match="no hash"):
        await _check_cdn_chunk(
            Mock(invoke=AsyncMock(return_value=[])),
            file_token=b"token",
            file_hashes={},
            offset=0,
            chunk=b"x",
        )


async def test_a_cdn_hash_of_zero_length_is_refused() -> None:
    file_hashes = {
        0: raw.types.FileHash(
            offset=0,
            limit=0,
            hash=b"",
        ),
    }

    with pytest.raises(CDNFileHashMismatch, match="no hash"):
        await _check_cdn_chunk(
            AsyncMock(),
            file_token=b"token",
            file_hashes=file_hashes,
            offset=0,
            chunk=b"x",
        )
