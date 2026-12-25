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

"""A client cut down to the download path, shared by every test that runs a download."""

from __future__ import annotations as _annotations

import asyncio
from typing import TYPE_CHECKING

from pyrogram import Client, raw

if TYPE_CHECKING:
    from concurrent.futures import Executor


def file_part(data: bytes) -> raw.types.upload.File:
    return raw.types.upload.File(
        type=raw.types.storage.FileUnknown(),
        mtime=0,
        bytes=data,
    )


class MediaSession:
    """A media session serving one fixed payload in 1 MiB chunks."""

    def __init__(
        self,
        payload: bytes,
        answers: dict[int, raw.types.upload.File] | None = None,
        *,
        thumbnails: dict[str, bytes] | None = None,
    ) -> None:
        self._payload = payload

        # Given in place of the chunk at that byte offset.
        self._answers: dict[int, raw.types.upload.File] = answers or {}

        # Served instead of `payload` when the request names that `thumb_size`.
        self._thumbnails: dict[str, bytes] = thumbnails or {}

    async def invoke(
        self,
        query: raw.functions.upload.GetFile,
        *,
        sleep_threshold: int = 0,
    ) -> raw.types.upload.File:
        if query.offset in self._answers:
            return self._answers[query.offset]

        payload = self._thumbnails.get(query.location.thumb_size, self._payload)

        return file_part(payload[query.offset : query.offset + query.limit])


class Downloader:
    """A client cut down to the download path: the real loop over a stubbed network."""

    handle_download = Client.handle_download
    _write_download = Client._write_download
    get_file = Client.get_file

    def __init__(
        self,
        payload: bytes,
        answers: dict[int, raw.types.upload.File] | None = None,
        *,
        thumbnails: dict[str, bytes] | None = None,
    ) -> None:
        self._payload = payload
        self._answers = answers
        self._thumbnails = thumbnails
        self.get_file_semaphore = asyncio.Semaphore(1)
        self.executor: Executor | None = None

    @property
    def loop(self) -> asyncio.AbstractEventLoop:
        return asyncio.get_event_loop()

    async def get_session(
        self,
        dc_id: int,
        *,
        is_media: bool = False,
    ) -> MediaSession:
        return MediaSession(
            self._payload,
            self._answers,
            thumbnails=self._thumbnails,
        )
