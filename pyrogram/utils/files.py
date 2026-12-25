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

"""Local files opened in a worker thread and closed on every way out, a cancelled open included.

`aiofiles.open` runs the real `open()` in a thread, so a cancel that lands while it runs
leaves the thread to create the file and hand the open object to nobody. Every file the
library opens goes through `open_file`, which waits that open out and closes what it gave.
"""

from __future__ import annotations as _annotations

import asyncio
import contextlib
import functools
import os
from typing import TYPE_CHECKING, Any, Literal

import aiofiles.threadpool

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator
    from io import BufferedReader, BufferedWriter

    from aiofiles.threadpool.binary import AsyncBufferedIOBase

    from pyrogram._typing import PathType


async def _wait_through_cancels(future: asyncio.Future[Any]) -> bool:
    """Wait for ``future`` to finish, and say whether a cancellation arrived meanwhile."""
    cancelled: bool = False

    while not future.done():
        try:
            await asyncio.shield(future)
        except asyncio.CancelledError:
            cancelled = True

    return cancelled


def _close_and_remove(
    file: BufferedReader | BufferedWriter,
    *,
    path: PathType,
    remove: bool,
) -> None:
    file.close()

    if remove:
        os.remove(path)


@contextlib.asynccontextmanager
async def open_file(
    path: PathType,
    *,
    mode: Literal["rb", "wb"],
    discard_on_error: bool = False,
) -> AsyncGenerator[AsyncBufferedIOBase]:
    """Open ``path`` in a worker thread, closing it however the block ends.

    With ``discard_on_error``, a block that raises or is cancelled, during its final close
    too, deletes the file, so no half-written file is left behind.
    """
    loop = asyncio.get_running_loop()

    # The open and the cleanup run as bare executor jobs rather than tasks, since `asyncio.run`
    #  cancels every task at shutdown but waits for the default executor's jobs to finish:
    #  https://github.com/python/cpython/blob/ebf955df7a89ed0c7968f79faec1de49f61ed7cb/Lib/asyncio/runners.py#L71-L74
    #  `sync_open` and `wrap` are the pair `aiofiles.open` runs, and the README names both:
    #  https://github.com/Tinche/aiofiles/blob/348f5ef6561c2b2c8a7497bd10487eab4102332f/src/aiofiles/threadpool/__init__.py#L80-L95
    #  https://github.com/Tinche/aiofiles/blob/348f5ef6561c2b2c8a7497bd10487eab4102332f/README.md?plain=1#L149-L151
    opening = loop.run_in_executor(
        None,
        functools.partial(
            aiofiles.threadpool.sync_open,
            path,
            mode,
        ),
    )

    try:
        file = aiofiles.threadpool.wrap(await asyncio.shield(opening), loop=loop)
        yield file
        await file.close()
    except BaseException:
        cancelled = await _wait_through_cancels(opening)

        # An open that failed has no file to close; its error reached the caller already,
        #  unless a cancel arrived first, which then wins.
        if opening.exception() is None:
            cleanup = loop.run_in_executor(
                None,
                functools.partial(
                    _close_and_remove,
                    opening.result(),
                    path=path,
                    remove=discard_on_error,
                ),
            )

            cancelled = await _wait_through_cancels(cleanup) or cancelled
            cleanup.result()

        if cancelled:
            raise asyncio.CancelledError from None

        raise
