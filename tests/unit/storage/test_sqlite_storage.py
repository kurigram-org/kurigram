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

from __future__ import annotations as _annotations

import sqlite3
from pathlib import Path

import aiofiles.os
import pytest

from pyrogram.storage.sqlite_storage import SQLiteStorage


@pytest.mark.asyncio
async def test_conn_property_round_trips_the_connection() -> None:
    # self.conn moved from a plain attribute (declared non-Optional via a
    #  `# type:` comment but assigned None in __init__) to a property backed by
    #  self._conn, so open()/close() and every query still have to see the same
    #  connection object through the ordinary self.conn read/write syntax.
    storage = SQLiteStorage("test", Path(), in_memory=True)

    await storage.open()
    assert await storage.is_bot() is None

    await storage.date(0)
    assert await storage.date() == 0

    await storage.close()


def test_conn_raises_before_open() -> None:
    storage = SQLiteStorage("test", Path(), in_memory=True)

    with pytest.raises(RuntimeError):
        _ = storage.conn


@pytest.mark.asyncio
async def test_a_save_that_meets_a_reader_lock_keeps_the_writes(tmp_path: Path) -> None:
    storage = SQLiteStorage("locked", tmp_path)

    await storage.open()
    await storage.save()

    storage.conn.execute("PRAGMA busy_timeout = 0")
    await storage.update_peers([(42, 1, "user", None)])

    reader = sqlite3.connect(tmp_path / "locked.session", isolation_level=None)
    reader.execute("BEGIN")
    reader.execute("SELECT COUNT(*) FROM peers").fetchone()

    try:
        with pytest.raises(sqlite3.OperationalError, match="database is locked"):
            await storage.save()
    finally:
        reader.execute("COMMIT")

    await storage.save()

    try:
        assert reader.execute("SELECT id FROM peers").fetchall() == [(42,)]
    finally:
        reader.close()
        await storage.close()


@pytest.mark.asyncio
async def test_delete_removes_the_session_file(tmp_path: Path) -> None:
    storage = SQLiteStorage("gone", tmp_path)

    await storage.open()
    await storage.close()
    await storage.delete()

    assert await aiofiles.os.listdir(tmp_path) == []


@pytest.mark.asyncio
async def test_a_reopened_session_file_keeps_what_was_written(tmp_path: Path) -> None:
    storage = SQLiteStorage("kept", tmp_path)

    await storage.open()
    await storage.dc_id(4)
    await storage.close()

    reopened = SQLiteStorage("kept", tmp_path)

    await reopened.open()

    try:
        assert await reopened.dc_id() == 4
    finally:
        await reopened.close()
