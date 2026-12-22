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

"""`open_file` closes what it opened on every way out and never outlives the loop."""

from __future__ import annotations as _annotations

import asyncio
import subprocess
import sys
import threading
from typing import TYPE_CHECKING, Any, Final

import aiofiles.os
import pytest

from pyrogram import utils

if TYPE_CHECKING:
    from collections.abc import Coroutine
    from pathlib import Path

    from tests.unit.conftest import HeldOpen

# A writer cancelled mid-block whose cleanup hangs in `close()` while `asyncio.run` shuts
#  down, which then cancels that cleanup too.
_SHUTDOWN_DURING_CLEANUP: Final[str] = """
import asyncio
import sys

from aiofiles.threadpool.binary import AsyncBufferedIOBase

from pyrogram import utils


async def close_that_hangs(self):
    await asyncio.Event().wait()


AsyncBufferedIOBase.close = close_that_hangs


async def write(started):
    async with utils.open_file(sys.argv[1], mode="wb", discard_on_error=True):
        started.set()
        await asyncio.Event().wait()


async def leave_a_cleanup_pending():
    started = asyncio.Event()
    writer = asyncio.create_task(write(started))
    await started.wait()

    writer.cancel()
    await asyncio.sleep(0)


asyncio.run(leave_a_cleanup_pending())
"""


async def test_an_open_that_fails_raises_its_own_error(tmp_path: Path) -> None:
    with pytest.raises(OSError):
        async with utils.open_file(tmp_path, mode="wb"):
            pass


async def test_a_block_that_raises_deletes_the_file_it_was_writing(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="bad chunk"):
        async with utils.open_file(
            tmp_path / "f.bin",
            mode="wb",
            discard_on_error=True,
        ) as file:
            await file.write(b"half")
            raise ValueError("bad chunk")

    assert await aiofiles.os.listdir(tmp_path) == []


def _run_in_a_thread(main: Coroutine[Any, Any, None]) -> threading.Thread:
    # The test already runs inside a loop, and `asyncio.run` refuses to start a second one there.
    runner = threading.Thread(
        target=asyncio.run,
        args=(main,),
        daemon=True,
    )

    runner.start()
    runner.join(timeout=5)

    return runner


# `asyncio.run` cancels every task left when its coroutine returns, which is what a Ctrl+C
#  during a download does.
def test_an_open_still_running_when_the_loop_shuts_down_is_closed(
    tmp_path: Path,
    held_open: HeldOpen,
) -> None:
    async def write() -> None:
        async with utils.open_file(
            tmp_path / "f.bin",
            mode="wb",
            discard_on_error=True,
        ):
            pass

    async def leave_an_open_pending() -> None:
        asyncio.create_task(write())
        await asyncio.to_thread(held_open.opened.wait)
        held_open.release.set()

    runner = _run_in_a_thread(leave_an_open_pending())

    assert not runner.is_alive()
    assert [file.closed for file in held_open.files] == [True]


def test_a_cleanup_the_loop_shutdown_cancels_ends(tmp_path: Path) -> None:
    # In a child process, because a cleanup that never ends spins without yielding and
    #  starves the test runner of the GIL; the timeout kills it instead.
    finished = subprocess.run(
        [sys.executable, "-c", _SHUTDOWN_DURING_CLEANUP, str(tmp_path / "f.bin")],
        capture_output=True,
        check=False,
        encoding="utf-8",
        timeout=30,
    )

    assert finished.returncode == 0, finished.stderr
