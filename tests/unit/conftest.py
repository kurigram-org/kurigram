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

"""Shared unit fixtures: an upload recorder, a file held mid-open, and an offline client whose requests a scripted Telegram answers."""

from __future__ import annotations as _annotations

import threading
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, BinaryIO, Final

import aiofiles.threadpool
import pytest

from pyrogram import Client, raw, utils
from pyrogram.methods.account.add_profile_audio import AddProfileAudio
from pyrogram.methods.chats.set_chat_photo import SetChatPhoto
from pyrogram.methods.messages.edit_inline_media import EditInlineMedia
from pyrogram.methods.messages.send_animation import SendAnimation
from pyrogram.methods.messages.send_audio import SendAudio
from pyrogram.methods.messages.send_paid_media import SendPaidMedia
from pyrogram.methods.messages.send_photo import SendPhoto
from pyrogram.methods.messages.send_sticker import SendSticker
from pyrogram.methods.messages.send_video import SendVideo
from pyrogram.methods.messages.send_video_note import SendVideoNote
from pyrogram.methods.messages.send_voice import SendVoice
from pyrogram.parser import Parser

if TYPE_CHECKING:
    from collections.abc import Callable, Generator, Sequence
    from pathlib import Path

    from pyrogram._typing import PathType
    from pyrogram.raw.core import TLObject

UPLOADED_FILE: Final[raw.types.InputFile] = raw.types.InputFile(
    id=1234567890,
    parts=1,
    name="upload.bin",
    md5_checksum="",
)


class InvokeCalled(Exception):
    """Raised by the recorder's `invoke`, so a test stops where the request would leave."""


class UploadRecorder(
    AddProfileAudio,
    EditInlineMedia,
    SendAnimation,
    SendAudio,
    SendPaidMedia,
    SendPhoto,
    SendSticker,
    SendVideo,
    SendVideoNote,
    SendVoice,
    SetChatPhoto,
):
    """A client that records every path handed to `save_file` and stops at the first `invoke`."""

    mimetypes = Client.mimetypes
    guess_mime_type = Client.guess_mime_type

    def __init__(self) -> None:
        self.parser = Parser(None)
        self._uploaded: list[PathType | BinaryIO] = []

    @property
    def uploaded(self) -> Sequence[PathType | BinaryIO]:
        return self._uploaded

    def rnd_id(self) -> int:
        return 1

    async def resolve_peer(self, peer_id: int | str) -> raw.base.InputPeer:
        return raw.types.InputPeerChat(chat_id=int(peer_id))

    async def get_session(
        self,
        dc_id: int,
        *,
        is_media: bool = False,
    ) -> None:
        return None

    async def save_file(
        self,
        path: PathType | BinaryIO | None,
        file_id: int | None = None,
        file_part: int = 0,
        progress: Callable | None = None,
        progress_args: tuple = (),
    ) -> raw.types.InputFile | None:
        if path is None:
            return None

        self._uploaded.append(path)

        return UPLOADED_FILE

    async def invoke(
        self,
        query: raw.core.TLObject,
        business_connection_id: str | None = None,
    ) -> raw.core.TLObject:
        raise InvokeCalled


@pytest.fixture
def upload_recorder() -> UploadRecorder:
    return UploadRecorder()


@pytest.fixture
def local_file(tmp_path: Path) -> str:
    """A real file on disk, which every sender must upload rather than read as a `file_id`."""
    path: Path = tmp_path / "local.bin"
    path.write_bytes(b"x")

    return str(path)


@dataclass(frozen=True)
class HeldOpen:
    """An `aiofiles.open` that stops in its worker thread right after the real `open()`."""

    opened: threading.Event = field(default_factory=threading.Event)
    release: threading.Event = field(default_factory=threading.Event)
    files: list[BinaryIO] = field(default_factory=list)


@pytest.fixture
def held_open(monkeypatch: pytest.MonkeyPatch) -> Generator[HeldOpen]:
    """Holds every `aiofiles.open` until the test sets `release`, so a cancel lands mid-open."""
    held = HeldOpen()
    real_open = open

    # `aiofiles` passes its whole `open()` signature through to this.
    def open_and_hold(
        *args: Any,
        **kwargs: Any,
    ) -> BinaryIO:
        file = real_open(*args, **kwargs)
        held.files.append(file)
        held.opened.set()
        held.release.wait()

        return file

    monkeypatch.setattr(aiofiles.threadpool, "sync_open", open_and_hold)

    yield held

    # A test that failed before releasing must not leave a worker thread blocked forever.
    held.release.set()


@dataclass
class TelegramDouble:
    """Answers a request from `answers` by its type, else with `answer`, recording it in `queries`."""

    answer: TLObject | Exception = field(
        default_factory=lambda: raw.types.messages.Messages(
            messages=[],
            chats=[],
            users=[],
            topics=[],
        )
    )

    answers: dict[type[TLObject], TLObject | Exception] = field(default_factory=dict)

    queries: list[TLObject] = field(default_factory=list)

    async def invoke(
        self,
        query: TLObject,
        *,
        sleep_threshold: float | None = None,
    ) -> TLObject:
        self.queries.append(query)

        answer = self.answers.get(type(query), self.answer)

        if isinstance(answer, Exception):
            raise answer

        return answer


async def _resolve_peer(peer_id: int | str) -> raw.base.InputPeer:
    raw_peer_id = utils.get_raw_peer_id(int(peer_id))

    if utils.get_peer_type(int(peer_id)) == "channel":
        return raw.types.InputPeerChannel(
            channel_id=raw_peer_id,
            access_hash=0,
        )

    return raw.types.InputPeerUser(
        user_id=raw_peer_id,
        access_hash=0,
    )


@pytest.fixture
def telegram() -> TelegramDouble:
    return TelegramDouble()


@pytest.fixture
def scripted_client(
    monkeypatch: pytest.MonkeyPatch,
    telegram: TelegramDouble,
) -> Client:
    client = Client(
        name="offline",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )

    monkeypatch.setattr(client, "invoke", telegram.invoke)
    monkeypatch.setattr(client, "resolve_peer", _resolve_peer)

    return client
