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

import asyncio
import contextlib
import functools
import inspect
import io
import logging
import math
import os
from hashlib import md5
from typing import TYPE_CHECKING, BinaryIO, overload

import aiofiles

import pyrogram
from pyrogram import StopTransmission, raw

if TYPE_CHECKING:
    from collections.abc import Callable

    from pyrogram._typing import PathType

log = logging.getLogger(__name__)


class _ThreadedReader:
    """A caller's binary file object, read off the event loop the way `aiofiles` reads a path."""

    def __init__(self, file: BinaryIO) -> None:
        self._file = file

    @property
    def name(self) -> str:
        return getattr(self._file, "name", "file.jpg")

    async def read(self, size: int) -> bytes:
        return await asyncio.to_thread(self._file.read, size)

    # Positional like `io.BufferedReader.seek`, which the `aiofiles` path reaches.
    async def seek(
        self,
        offset: int,
        whence: int = os.SEEK_SET,
        /,
    ) -> int:
        return await asyncio.to_thread(self._file.seek, offset, whence)

    async def tell(self) -> int:
        return await asyncio.to_thread(self._file.tell)


class SaveFile:
    # The three shapes below are what the body already does, so a caller storing the result
    #  into a required `InputFile` field is not asked to handle a `None` the arguments it
    #  passed cannot produce.
    #
    # Each repeats the implementation's `self`: a bare one reads as `SaveFile`, which is
    #  wider than `Client`, and an overload the implementation does not accept is an error.
    @overload
    async def save_file(
        self: pyrogram.Client,
        path: None,
        file_id: int | None = None,
        file_part: int = 0,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> None: ...

    @overload
    async def save_file(
        self: pyrogram.Client,
        path: PathType | BinaryIO,
        file_id: int,
        file_part: int = 0,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> None: ...

    @overload
    async def save_file(
        self: pyrogram.Client,
        path: PathType | BinaryIO,
        file_id: None = None,
        file_part: int = 0,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> raw.types.InputFile | raw.types.InputFileBig: ...

    async def save_file(
        self: pyrogram.Client,
        path: PathType | BinaryIO | None,
        file_id: int | None = None,
        file_part: int = 0,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> raw.types.InputFile | raw.types.InputFileBig | None:
        """Upload a file onto Telegram servers, without actually sending the message to anyone.
        Useful whenever an InputFile type is required.

        .. note::

            This is a utility method intended to be used **only** when working with raw
            :obj:`functions <pyrogram.raw.functions>` (i.e: a Telegram API method you wish to use which is not
            available yet in the Client class as an easy-to-use method).

        .. include:: /_includes/usable-by/users-bots.rst

        Parameters:
            path (``str`` | ``os.PathLike`` | ``BinaryIO``):
                The path of the file you want to upload that exists on your local machine or a binary file-like object
                with its attribute ".name" set for in-memory uploads.

            file_id (``int``, *optional*):
                In case a file part expired, pass the file_id and the file_part to retry uploading that specific chunk.

            file_part (``int``, *optional*):
                In case a file part expired, pass the file_id and the file_part to retry uploading that specific chunk.

            progress (``Callable``, *optional*):
                Pass a callback function to view the file transmission progress.
                The function must take *(current, total)* as positional arguments (look at Other Parameters below for a
                detailed description) and will be called back each time a new file chunk has been successfully
                transmitted.

            progress_args (``tuple``, *optional*):
                Extra custom arguments for the progress callback function.
                You can pass anything you need to be available in the progress callback scope; for example, a Message
                object or a Client instance in order to edit the message with the updated progress status.

        Other Parameters:
            current (``int``):
                The amount of bytes transmitted so far.

            total (``int``):
                The total size of the file.

            *args (``tuple``, *optional*):
                Extra custom arguments as defined in the ``progress_args`` parameter.
                You can either keep ``*args`` or add every single extra argument in your function signature.

        Returns:
            ``InputFile`` | ``None``: On success, the uploaded file is returned in form of an InputFile object. In case
            *path* is None, and in case *file_id* is given so that a single missing part is uploaded instead of the
            whole file, None is returned. A failed upload raises.

        Raises:
            RPCError: In case of a Telegram RPC error, including one that happened while a part was being sent.
        """
        # The stack closes a file opened here on every way out, the early `ValueError`s
        #  included; a file object the caller opened stays theirs to close.
        async with self.save_file_semaphore, contextlib.AsyncExitStack() as stack:
            if path is None:
                return None

            failures: list[Exception] = []

            async def worker(session):
                while True:
                    data = await queue.get()

                    if data is None:
                        return

                    try:
                        await session.invoke(data)
                    except Exception as e:
                        # The failure is remembered rather than raised, because a worker that stops
                        #  consuming leaves the producer below blocked forever on `queue.put()`, since
                        #  the queue holds one item. It is raised at the end, once every worker has drained.
                        log.exception(e)
                        failures.append(e)

            part_size = 512 * 1024

            if isinstance(path, (str, os.PathLike)):
                file = await stack.enter_async_context(aiofiles.open(path, "rb"))
            elif isinstance(path, io.IOBase):
                file = _ThreadedReader(path)
            else:
                raise ValueError(
                    "Invalid file. Expected a file path as string or a binary (not text) file pointer"
                )

            file_name = file.name

            await file.seek(0, os.SEEK_END)
            file_size = await file.tell()
            await file.seek(0)

            if file_size == 0:
                raise ValueError("File size equals to 0 B")

            if self.me and self.me.is_premium:
                file_size_limit_mib = 4000
            else:
                file_size_limit_mib = 2000

            if file_size > file_size_limit_mib * 1024 * 1024:
                raise ValueError(f"Can't upload files bigger than {file_size_limit_mib} MiB")

            file_total_parts = int(math.ceil(file_size / part_size))
            is_big = file_size > 10 * 1024 * 1024
            workers_count = 4 if is_big else 1
            is_missing_part = file_id is not None
            file_id = file_id or self.rnd_id()
            md5_sum = md5() if not is_big and not is_missing_part else None
            dc_id = await self.storage.dc_id()

            session = await self.get_session(dc_id, is_media=True)

            workers = [asyncio.create_task(worker(session)) for _ in range(workers_count)]
            queue = asyncio.Queue(1)

            try:
                await file.seek(part_size * file_part)

                while True:
                    chunk = await file.read(part_size)

                    if not chunk:
                        if not is_big and not is_missing_part:
                            md5_sum = "".join([hex(i)[2:].zfill(2) for i in md5_sum.digest()])
                        break

                    if is_big:
                        rpc = raw.functions.upload.SaveBigFilePart(
                            file_id=file_id,
                            file_part=file_part,
                            file_total_parts=file_total_parts,
                            bytes=chunk,
                        )
                    else:
                        rpc = raw.functions.upload.SaveFilePart(
                            file_id=file_id, file_part=file_part, bytes=chunk
                        )

                    await queue.put(rpc)

                    if is_missing_part:
                        break

                    if not is_big and not is_missing_part:
                        md5_sum.update(chunk)

                    file_part += 1

                    if progress:
                        func = functools.partial(
                            progress,
                            min(file_part * part_size, file_size),
                            file_size,
                            *progress_args,
                        )

                        if inspect.iscoroutinefunction(progress):
                            await func()
                        else:
                            await asyncio.get_running_loop().run_in_executor(self.executor, func)
            except StopTransmission:
                raise
            except Exception as e:
                log.exception(e)
                raise
            finally:
                for _ in workers:
                    await queue.put(None)

                await asyncio.gather(*workers)

            # Outside the `finally` on purpose: a worker only reports a failed part once it has been
            #  woken up and drained above, so a check any earlier can miss it.
            if failures:
                raise failures[0]

            if is_missing_part:
                return None

            if is_big:
                return raw.types.InputFileBig(id=file_id, parts=file_total_parts, name=file_name)

            return raw.types.InputFile(
                id=file_id, parts=file_total_parts, name=file_name, md5_checksum=md5_sum
            )
