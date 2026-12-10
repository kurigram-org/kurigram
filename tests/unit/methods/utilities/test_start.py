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

"""`start()` records the loop it runs on, and rebuilds what binds to a loop.

`pyrogram/sync.py` needs a loop object to hand a coroutine to from a thread that is
running none of its own, and asyncio offers no way to ask another thread which loop it
drives.

A running client also commits its storage every `Client.STORAGE_SAVE_INTERVAL` seconds.
The storage writes peers and update states without a commit, so until the next `save()`
another reader of the session file sees none of them and a crash loses them all.
"""

from __future__ import annotations as _annotations

import asyncio
import logging
import sqlite3
import typing

import pytest

from pyrogram import Client


def stop_before_the_network() -> typing.NoReturn:
    """`start()` rebuilds the loop-bound primitives before it loads a plugin."""
    raise RuntimeError("far enough")


async def test_starting_a_client_records_the_loop_for_the_sync_bridge(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(client, "load_plugins", stop_before_the_network)

    with pytest.raises(RuntimeError, match="far enough"):
        await client.start()

    # The record is private and `pyrogram/sync.py` is its only reader.
    assert client._loop is asyncio.get_running_loop()


async def test_start_rebuilds_everything_that_binds_to_a_loop(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(client, "load_plugins", stop_before_the_network)

    built_by_the_constructor = [
        client.sessions_lock,
        client.save_file_semaphore,
        client.get_file_semaphore,
        client.updates_watchdog_event,
        client.message_cache._lock,
        client.topic_cache._lock,
    ]

    with pytest.raises(RuntimeError, match="far enough"):
        await client.start()

    built_by_start = [
        client.sessions_lock,
        client.save_file_semaphore,
        client.get_file_semaphore,
        client.updates_watchdog_event,
        client.message_cache._lock,
        client.topic_cache._lock,
    ]

    assert all(
        new is not old for new, old in zip(built_by_start, built_by_the_constructor, strict=True)
    )


def test_the_constructor_takes_no_loop() -> None:
    handed_loop = asyncio.new_event_loop()

    try:
        with pytest.raises(TypeError, match="unexpected keyword argument 'loop'"):
            Client(
                name="handed_loop_probe",
                in_memory=True,
                # The parameter being gone is the subject of this test, so `ty` reporting it
                #  as unknown is the same claim made statically.
                loop=handed_loop,  # ty: ignore[unknown-argument]
            )

    finally:
        handed_loop.close()


@pytest.mark.parametrize(
    "no_updates",
    [
        pytest.param(False, id="with-updates"),
        pytest.param(True, id="no-updates"),
    ],
)
async def test_a_running_client_commits_its_storage_writes(
    offline_client: Client,
    monkeypatch: pytest.MonkeyPatch,
    *,
    no_updates: bool,
) -> None:
    offline_client.no_updates = no_updates
    monkeypatch.setattr(offline_client, "STORAGE_SAVE_INTERVAL", 0)

    await offline_client.start()

    saved = asyncio.Event()
    save = offline_client.storage.save

    async def save_and_signal() -> None:
        await save()
        saved.set()

    monkeypatch.setattr(offline_client.storage, "save", save_and_signal)

    try:
        await offline_client.storage.update_peers([(42, 1, "user", None)])
        await asyncio.wait_for(saved.wait(), timeout=1)

        assert not offline_client.storage.conn.in_transaction
    finally:
        await offline_client.stop()


async def test_a_failed_storage_save_is_logged_and_retried(
    offline_client: Client,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    monkeypatch.setattr(offline_client, "STORAGE_SAVE_INTERVAL", 0)

    await offline_client.start()

    locked = sqlite3.OperationalError("database is locked")
    attempts: list[int] = []
    retried = asyncio.Event()

    async def fail_once() -> None:
        attempts.append(len(attempts))

        if len(attempts) == 1:
            raise locked

        retried.set()

    monkeypatch.setattr(offline_client.storage, "save", fail_once)

    try:
        with caplog.at_level(logging.ERROR, logger="pyrogram.client"):
            await asyncio.wait_for(retried.wait(), timeout=1)

        assert [record.exc_info[1] for record in caplog.records if record.exc_info] == [locked]
    finally:
        await offline_client.stop()


async def test_the_storage_saver_waits_its_interval_between_saves(
    offline_client: Client,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    await offline_client.start()

    saves: list[None] = []

    async def count_saves() -> None:
        saves.append(None)

    monkeypatch.setattr(offline_client.storage, "save", count_saves)

    try:
        for _ in range(10):
            await asyncio.sleep(0)

        assert saves == []
    finally:
        await offline_client.stop()
