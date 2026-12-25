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
from io import BytesIO
from typing import TYPE_CHECKING, BinaryIO, Final, cast

import pytest

import pyrogram
from pyrogram import StopTransmission, raw, types
from pyrogram.methods.advanced.save_file import SaveFile

if TYPE_CHECKING:
    from collections.abc import Generator
    from concurrent.futures import Executor
    from pathlib import Path

    from tests.unit.conftest import HeldOpen

_PART_SIZE: Final[int] = 512 * 1024

# `rnd_id()` below answers with this too, so a re-upload addresses the same file as the
#  upload that produced it.
_FILE_ID: Final[int] = 1234567890


class Storage:
    async def dc_id(self) -> int:
        return 2


class Media:
    """A media session that records the parts it was asked to save."""

    def __init__(self, rejects_part: int | None = None) -> None:
        self.rejects_part = rejects_part
        self.saved_parts: list[int] = []

    async def invoke(
        self,
        query: raw.functions.upload.SaveFilePart | raw.functions.upload.SaveBigFilePart,
    ) -> None:
        if query.file_part == self.rejects_part:
            raise ConnectionError("the server closed the connection")

        self.saved_parts.append(query.file_part)


class Uploader(SaveFile):
    def __init__(self, media: Media) -> None:
        self.media = media
        self.me: types.User | None = None
        self.storage = Storage()
        self.executor: Executor | None = None
        self.save_file_semaphore = asyncio.Semaphore(1)

    @property
    def loop(self) -> asyncio.AbstractEventLoop:
        return asyncio.get_event_loop()

    def rnd_id(self) -> int:
        return _FILE_ID

    async def get_session(self, dc_id: int, *, is_media: bool = False) -> Media:
        return self.media


def uploader(media: Media) -> pyrogram.Client:
    # `Uploader` subclasses only the mixin, and the `save_file` overloads pin
    #  `self: pyrogram.Client`.
    return cast("pyrogram.Client", Uploader(media))


@pytest.fixture
def three_parts(tmp_path: Path) -> str:
    path = tmp_path / "upload.bin"
    path.write_bytes(b"x" * (2 * _PART_SIZE + 1))

    return str(path)


@pytest.fixture
def opened_by_the_caller(three_parts: str) -> Generator[BinaryIO]:
    with open(three_parts, "rb") as file:
        yield file


@pytest.mark.asyncio
async def test_a_finished_upload_describes_every_part(three_parts: str) -> None:
    media = Media()

    file = await uploader(media).save_file(three_parts)

    assert isinstance(file, raw.types.InputFile)
    assert file.parts == 3
    assert media.saved_parts == [0, 1, 2]


@pytest.mark.asyncio
async def test_a_part_the_server_refused_reaches_the_caller(three_parts: str) -> None:
    # The failure used to be logged inside the worker and nowhere else: `save_file()` handed back
    #  an `InputFile` for a file the server never received in full, and the send that followed
    #  failed with an unrelated error (much later still, for a caller that stored the id).
    media = Media(rejects_part=1)

    with pytest.raises(ConnectionError):
        await uploader(media).save_file(three_parts)


@pytest.mark.asyncio
async def test_the_parts_around_the_refused_one_are_still_sent(three_parts: str) -> None:
    media = Media(rejects_part=1)

    with pytest.raises(ConnectionError):
        await uploader(media).save_file(three_parts)

    # The upload is not aborted mid-way: a worker that stops consuming leaves the producer
    #  blocked on a queue of size one, so every part is offered and only the answer is remembered.
    assert media.saved_parts == [0, 2]


@pytest.mark.asyncio
async def test_re_uploading_one_missing_part_answers_with_nothing(three_parts: str) -> None:
    media = Media()

    file = await uploader(media).save_file(
        three_parts,
        file_id=_FILE_ID,
        file_part=1,
    )

    assert file is None
    assert media.saved_parts == [1]


@pytest.mark.asyncio
async def test_a_missing_part_the_server_refused_reaches_the_caller_too(three_parts: str) -> None:
    media = Media(rejects_part=1)

    with pytest.raises(ConnectionError):
        await uploader(media).save_file(
            three_parts,
            file_id=_FILE_ID,
            file_part=1,
        )


@pytest.mark.asyncio
async def test_no_path_is_not_an_upload_at_all() -> None:
    assert await uploader(Media()).save_file(None) is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "asynchronous",
    [
        pytest.param(True, id="async-callback"),
        pytest.param(False, id="sync-callback-via-executor"),
    ],
)
async def test_stop_transmission_from_a_progress_callback_ends_the_upload(
    three_parts: str,
    *,
    asynchronous: bool,
) -> None:
    media = Media()
    calls: list[int] = []

    def cancel_on_second_part(current: int, total: int) -> None:
        calls.append(current)

        if len(calls) == 2:
            raise StopTransmission

    async def asynchronous_cancel(current: int, total: int) -> None:
        cancel_on_second_part(current, total)

    progress = asynchronous_cancel if asynchronous else cancel_on_second_part

    with pytest.raises(StopTransmission):
        await uploader(media).save_file(three_parts, progress=progress)

    # The abort lands between parts: the two already produced were sent, the third never was.
    assert media.saved_parts == [0, 1]


@pytest.mark.asyncio
async def test_a_file_object_is_uploaded_part_by_part_like_a_path() -> None:
    media = Media()

    file = await uploader(media).save_file(BytesIO(b"x" * (2 * _PART_SIZE + 1)))

    assert isinstance(file, raw.types.InputFile)
    assert file.parts == 3
    assert media.saved_parts == [0, 1, 2]


@pytest.mark.asyncio
async def test_a_file_object_without_a_name_uploads_under_the_fallback_one() -> None:
    # A wrapper that answers a missing `.name` with `None` instead of raising puts that
    #  `None` into `InputFile`, where it fails to serialize.
    file = await uploader(Media()).save_file(BytesIO(b"x"))

    assert isinstance(file, raw.types.InputFile)
    assert file.name == "file.jpg"


@pytest.mark.asyncio
async def test_a_file_object_that_has_a_name_uploads_under_it() -> None:
    payload = BytesIO(b"x")
    payload.name = "note.txt"

    file = await uploader(Media()).save_file(payload)

    assert isinstance(file, raw.types.InputFile)
    assert file.name == "note.txt"


@pytest.mark.asyncio
async def test_a_file_object_the_caller_opened_stays_open(opened_by_the_caller: BinaryIO) -> None:
    await uploader(Media()).save_file(opened_by_the_caller)

    assert not opened_by_the_caller.closed


@pytest.fixture
def empty(tmp_path: Path) -> str:
    path: Path = tmp_path / "empty.bin"
    path.touch()

    return str(path)


@pytest.fixture
def over_the_size_limit(tmp_path: Path) -> str:
    path: Path = tmp_path / "huge.bin"

    # Sparse on Linux and macOS, so the file costs no disk; one byte past the 2000 MiB a
    #  non-premium account may upload.
    with path.open("wb") as file:
        file.truncate(2000 * 1024 * 1024 + 1)

    return str(path)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("fixture_name", "message"),
    [
        pytest.param("empty", "File size equals to 0 B", id="empty"),
        pytest.param("over_the_size_limit", "bigger than 2000 MiB", id="over-the-size-limit"),
    ],
)
async def test_a_refused_path_is_closed_before_the_error_reaches_the_caller(
    request: pytest.FixtureRequest,
    *,
    fixture_name: str,
    message: str,
) -> None:
    # The suite turns an unclosed file into an error, so a leak fails this test even though
    #  the `ValueError` is the expected outcome.
    path: str = request.getfixturevalue(fixture_name)

    with pytest.raises(ValueError, match=message):
        await uploader(Media()).save_file(path)


@pytest.mark.asyncio
async def test_an_upload_cancelled_while_its_file_opens_closes_it(
    three_parts: str,
    held_open: HeldOpen,
) -> None:
    media = Media()
    task = asyncio.create_task(uploader(media).save_file(three_parts))
    await asyncio.to_thread(held_open.opened.wait)

    task.cancel()
    held_open.release.set()
    await asyncio.wait([task])

    assert task.cancelled()
    assert [file.closed for file in held_open.files] == [True]
    assert media.saved_parts == []
