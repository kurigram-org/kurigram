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
from typing import TYPE_CHECKING, Any, Literal

import aiofiles.os
import aiofiles.threadpool

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Coroutine

    from aiofiles.threadpool.binary import AsyncBufferedIOBase

    from pyrogram._typing import PathType


async def _run_through_cancels(cleanup: Coroutine[Any, Any, None]) -> None:
    """Run `cleanup` to its end, then raise any cancellation that arrived meanwhile."""
    task = asyncio.ensure_future(cleanup)
    cancelled: bool = False

    # The loop ends on `done()` rather than on a clean return, because `asyncio.run` cancels
    #  the cleanup task itself at shutdown, and `shield` then raises at once on every pass.
    while not task.done():
        try:
            await asyncio.shield(task)
        except asyncio.CancelledError:
            cancelled = True

    if cancelled:
        raise asyncio.CancelledError


def _open_and_wrap(
    path: PathType,
    *,
    mode: Literal["rb", "wb"],
    loop: asyncio.AbstractEventLoop,
) -> AsyncBufferedIOBase:
    # The pair `aiofiles.open` runs, and the README names both as the points to patch:
    #  https://github.com/Tinche/aiofiles/blob/348f5ef6561c2b2c8a7497bd10487eab4102332f/src/aiofiles/threadpool/__init__.py#L80-L95
    #  https://github.com/Tinche/aiofiles/blob/348f5ef6561c2b2c8a7497bd10487eab4102332f/README.md?plain=1#L149-L151
    return aiofiles.threadpool.wrap(aiofiles.threadpool.sync_open(path, mode), loop=loop)


async def _close(
    opening: asyncio.Future[AsyncBufferedIOBase],
    *,
    path: PathType,
    remove: bool,
) -> None:
    await asyncio.wait([opening])

    # An open that failed has no file to close; its error reached the caller already,
    #  unless a cancel arrived first, which then wins.
    if opening.exception() is not None:
        return

    await opening.result().close()

    if remove:
        await aiofiles.os.remove(path)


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

    # A bare executor future rather than the task `aiofiles.open` makes, since `asyncio.run`
    #  cancels every task at shutdown and the opened file would be lost with it; shielded,
    #  so a cancel leaves the open running and `_close` can close what it gives.
    opening = loop.run_in_executor(
        None,
        functools.partial(
            _open_and_wrap,
            path,
            mode=mode,
            loop=loop,
        ),
    )

    try:
        file = await asyncio.shield(opening)
        yield file
        await file.close()
    except BaseException:
        cleanup = _close(
            opening,
            path=path,
            remove=discard_on_error,
        )

        await _run_through_cancels(cleanup)
        raise
