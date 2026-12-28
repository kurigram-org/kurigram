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

import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import TYPE_CHECKING, BinaryIO, Final, Protocol

import pytest

from pyrogram import Client, raw, types
from pyrogram.file_id import FileId, FileType, ThumbnailSource

if TYPE_CHECKING:
    from collections.abc import Sequence

# `write()` only ever touches `client` through `client.resolve_peer(chat_id)`, and that
#  call is skipped whenever `chat_id` stays at its default `None` (see e.g.
#  `InputMediaPhoto.write`). Every case passing `None` raises before reaching any other use of
#  `client`, so passing `None` for it, as
#  `tests/unit/types/input_content/test_input_rich_message.py` does, keeps these
#  tests mock-free.
_MEDIA_FACTORIES = [
    pytest.param(types.InputMediaPhoto, id="photo"),
    pytest.param(types.InputMediaAnimation, id="animation"),
    pytest.param(types.InputMediaAudio, id="audio"),
    pytest.param(types.InputMediaDocument, id="document"),
    pytest.param(types.InputMediaSticker, id="sticker"),
    pytest.param(types.InputMediaVoiceNote, id="voice-note"),
    pytest.param(types.InputMediaVideo, id="video"),
    pytest.param(
        lambda media: types.InputMediaLivePhoto(media, photo="file_id_placeholder"),
        id="live-photo",
    ),
]


_VIDEO_FILE_ID: Final[str] = FileId(
    file_type=FileType.VIDEO,
    dc_id=2,
    media_id=31,
    access_hash=32,
    file_reference=b"video-ref",
).encode()

_PHOTO_FILE_ID: Final[str] = FileId(
    file_type=FileType.PHOTO,
    dc_id=2,
    media_id=41,
    access_hash=42,
    file_reference=b"photo-ref",
    thumbnail_source=ThumbnailSource.THUMBNAIL,
    thumbnail_file_type=FileType.PHOTO,
    thumbnail_size="x",
    volume_id=0,
    local_id=0,
).encode()

_VIDEO_FROM_FILE_ID: Final[raw.types.InputDocument] = raw.types.InputDocument(
    id=31,
    access_hash=32,
    file_reference=b"video-ref",
)

_PHOTO_FROM_FILE_ID: Final[raw.types.InputPhoto] = raw.types.InputPhoto(
    id=41,
    access_hash=42,
    file_reference=b"photo-ref",
)

_UPLOADED_VIDEO: Final[raw.types.InputDocument] = raw.types.InputDocument(
    id=11,
    access_hash=12,
    file_reference=b"uploaded-video",
)

_UPLOADED_PHOTO: Final[raw.types.InputPhoto] = raw.types.InputPhoto(
    id=21,
    access_hash=22,
    file_reference=b"uploaded-photo",
)


class _Progress(Protocol):
    def __call__(
        self,
        current: int,
        total: int,
        /,
    ) -> None: ...


@dataclass(frozen=True)
class _SavedFile:
    path: str | Path | BinaryIO
    progress: _Progress | None
    progress_args: tuple[str, ...]


class _MediaFactory(Protocol):
    def __call__(self, media: Path, /) -> types.InputMedia: ...


class _UploadReached(Exception):
    """Stops `write()` as soon as it hands the media over to be uploaded."""


class _RecordingClient:
    """Records what `write()` passes to `save_file`, then stops the upload.

    `guess_mime_type` answers None so every caller falls back to its own default; these
    tests are about which branch `write()` takes, not about mime detection.
    """

    def __init__(self) -> None:
        self._saved: list[str | Path | BinaryIO] = []

    @property
    def saved(self) -> Sequence[str | Path | BinaryIO]:
        return self._saved

    def guess_mime_type(self, filename: str | Path | BinaryIO) -> str | None:
        return None

    # Python resolves this attribute before it evaluates the query being passed to it,
    #  so it has to exist even though `save_file` raises while that query is still
    #  being built.
    async def invoke(self, query: raw.core.TLObject) -> raw.core.TLObject:
        raise AssertionError("`save_file` was expected to stop the upload first")

    async def save_file(
        self,
        path: str | Path | BinaryIO,
        *,
        progress: _Progress | None = None,
        progress_args: tuple[str, ...] = (),
    ) -> raw.base.InputFile:
        self._saved.append(path)

        raise _UploadReached


@pytest.mark.parametrize("factory", _MEDIA_FACTORIES)
async def test_write_raises_for_a_media_path_that_does_not_exist(
    tmp_path: Path,
    factory: _MediaFactory,
) -> None:
    missing: Path = tmp_path / "missing.jpg"

    with pytest.raises(FileNotFoundError, match=re.escape(str(missing))):
        await factory(missing).write(client=None)


class _PathShape(Protocol):
    def __call__(self, path: Path, /) -> Path | str: ...


@pytest.mark.parametrize(
    "path_shape",
    [
        pytest.param(Path, id="path"),
        pytest.param(str, id="str"),
        # CI runs on Linux and macOS only, so a `str` holding just backslashes never
        #  comes from `tmp_path` there.
        pytest.param(lambda path: str(PureWindowsPath(path)), id="windows-str"),
    ],
)
@pytest.mark.parametrize(
    "missing_side",
    [pytest.param("media", id="video-side"), pytest.param("photo", id="photo-side")],
)
async def test_live_photo_write_raises_for_a_path_that_does_not_exist(
    tmp_path: Path,
    *,
    path_shape: _PathShape,
    missing_side: str,
) -> None:
    missing = path_shape(tmp_path / "missing")
    media = (
        types.InputMediaLivePhoto(missing, photo=_PHOTO_FILE_ID)
        if missing_side == "media"
        else types.InputMediaLivePhoto(_VIDEO_FILE_ID, photo=missing)
    )

    with pytest.raises(FileNotFoundError, match=re.escape(str(missing))):
        await media.write(client=None)


async def test_video_write_raises_for_a_video_cover_path_that_does_not_exist(
    tmp_path: Path,
) -> None:
    # Regression test for the `video_cover` guard having been placed after the
    #  `re.match("^https?://", ...)` URL check instead of before it: a non-existent
    #  `Path` reached `re.match()` there and raised `TypeError` instead of this.
    missing: Path = tmp_path / "cover.jpg"
    media = types.InputMediaVideo("not-a-local-path", video_cover=missing)

    with pytest.raises(FileNotFoundError, match=re.escape(str(missing))):
        await media.write(client=None)


async def test_write_raises_for_a_path_like_that_is_not_a_pathlib_path(tmp_path: Path) -> None:
    # `save_file` opens anything `os.PathLike`, so the dispatch has to recognise the same
    #  set. Narrowing on `pathlib.Path` alone let a `PurePath` fall through to
    #  `re.match()`, which raised `TypeError: expected string or bytes-like object, got
    #  'PurePosixPath'` instead of naming the missing file.
    missing = PurePosixPath(tmp_path / "missing.jpg")

    with pytest.raises(FileNotFoundError, match=re.escape(str(missing))):
        await types.InputMediaPhoto(missing).write(client=None)


@pytest.mark.parametrize("factory", _MEDIA_FACTORIES)
async def test_write_uploads_a_media_path_that_exists(
    tmp_path: Path,
    factory: _MediaFactory,
) -> None:
    existing: Path = tmp_path / "media.bin"
    existing.write_bytes(b"payload")
    client = _RecordingClient()

    with pytest.raises(_UploadReached):
        await factory(existing).write(client=client)

    assert client.saved == [existing]


class _UploadingClient:
    """Answers every live photo upload with fixed ids and records what it was sent."""

    mimetypes = Client.mimetypes
    guess_mime_type = Client.guess_mime_type

    def __init__(self) -> None:
        self._saved: list[_SavedFile] = []
        self._queries: list[raw.functions.messages.UploadMedia] = []

    @property
    def saved(self) -> Sequence[_SavedFile]:
        return self._saved

    @property
    def queries(self) -> Sequence[raw.functions.messages.UploadMedia]:
        return self._queries

    async def save_file(
        self,
        path: str | Path | BinaryIO,
        *,
        progress: _Progress | None = None,
        progress_args: tuple[str, ...] = (),
    ) -> raw.base.InputFile:
        saved_file = _SavedFile(
            path=path,
            progress=progress,
            progress_args=progress_args,
        )

        self._saved.append(saved_file)

        return raw.types.InputFile(
            id=1,
            parts=1,
            name="upload",
            md5_checksum="",
        )

    async def invoke(self, query: raw.functions.messages.UploadMedia) -> raw.base.MessageMedia:
        self._queries.append(query)

        if isinstance(query.media, raw.types.InputMediaUploadedDocument):
            document = raw.types.Document(
                id=_UPLOADED_VIDEO.id,
                access_hash=_UPLOADED_VIDEO.access_hash,
                file_reference=_UPLOADED_VIDEO.file_reference,
                date=0,
                mime_type="video/mp4",
                size=1,
                dc_id=2,
                attributes=[],
            )

            return raw.types.MessageMediaDocument(document=document)

        photo = raw.types.Photo(
            id=_UPLOADED_PHOTO.id,
            access_hash=_UPLOADED_PHOTO.access_hash,
            file_reference=_UPLOADED_PHOTO.file_reference,
            date=0,
            sizes=[],
            dc_id=2,
        )

        return raw.types.MessageMediaPhoto(photo=photo)


def _progress(
    current: int,
    total: int,
    /,
) -> None:
    raise AssertionError("the fake `save_file` never reports progress")


@pytest.mark.parametrize(
    ("media_is_local", "photo_is_local", "video", "photo"),
    [
        pytest.param(
            True,
            True,
            _UPLOADED_VIDEO,
            _UPLOADED_PHOTO,
            id="local-video-local-photo",
        ),
        pytest.param(
            True,
            False,
            _UPLOADED_VIDEO,
            _PHOTO_FROM_FILE_ID,
            id="local-video-photo-file-id",
        ),
        pytest.param(
            False,
            True,
            _VIDEO_FROM_FILE_ID,
            _UPLOADED_PHOTO,
            id="video-file-id-local-photo",
        ),
        pytest.param(
            False,
            False,
            _VIDEO_FROM_FILE_ID,
            _PHOTO_FROM_FILE_ID,
            id="video-file-id-photo-file-id",
        ),
    ],
)
async def test_live_photo_write_mixes_local_files_and_file_ids(
    tmp_path: Path,
    *,
    media_is_local: bool,
    photo_is_local: bool,
    video: raw.types.InputDocument,
    photo: raw.types.InputPhoto,
) -> None:
    video_path: Path = tmp_path / "video.mp4"
    video_path.write_bytes(b"video")

    photo_path: Path = tmp_path / "photo.jpg"
    photo_path.write_bytes(b"photo")

    client = _UploadingClient()
    media = types.InputMediaLivePhoto(
        video_path if media_is_local else _VIDEO_FILE_ID,
        photo=photo_path if photo_is_local else _PHOTO_FILE_ID,
    )

    result = await media.write(
        client=client,
        progress=_progress,
        progress_args=("args",),
    )

    assert result == raw.types.InputMediaPhoto(
        id=photo,
        live_photo=True,
        video=video,
    )

    uploads = [(video_path, media_is_local), (photo_path, photo_is_local)]
    assert client.saved == [
        _SavedFile(
            path=upload_path,
            progress=_progress,
            progress_args=("args",),
        )
        for upload_path, is_local in uploads
        if is_local
    ]


async def test_live_photo_write_keeps_the_spoiler_on_both_uploads_and_the_result(
    tmp_path: Path,
) -> None:
    video_path: Path = tmp_path / "video.mp4"
    video_path.write_bytes(b"video")

    photo_path: Path = tmp_path / "photo.jpg"
    photo_path.write_bytes(b"photo")

    client = _UploadingClient()
    media = types.InputMediaLivePhoto(
        video_path,
        photo=photo_path,
        has_spoiler=True,
    )

    result = await media.write(client=client)

    assert result == raw.types.InputMediaPhoto(
        id=_UPLOADED_PHOTO,
        live_photo=True,
        spoiler=True,
        video=_UPLOADED_VIDEO,
    )

    uploaded_file = raw.types.InputFile(
        id=1,
        parts=1,
        name="upload",
        md5_checksum="",
    )

    assert client.queries == [
        raw.functions.messages.UploadMedia(
            peer=raw.types.InputPeerSelf(),
            media=raw.types.InputMediaUploadedDocument(
                mime_type="video/mp4",
                file=uploaded_file,
                spoiler=True,
                attributes=[
                    raw.types.DocumentAttributeVideo(
                        duration=0,
                        w=0,
                        h=0,
                    ),
                ],
            ),
        ),
        raw.functions.messages.UploadMedia(
            peer=raw.types.InputPeerSelf(),
            media=raw.types.InputMediaUploadedPhoto(
                file=uploaded_file,
                spoiler=True,
            ),
        ),
    ]


async def test_live_photo_write_uploads_an_open_photo_file(tmp_path: Path) -> None:
    # `os.path.isfile` raises `TypeError` on a file object, so it must never be asked
    #  about one: `stat: path should be string, bytes, os.PathLike or integer, not
    #  BufferedReader`.
    photo_path: Path = tmp_path / "photo.jpg"
    photo_path.write_bytes(b"photo")
    client = _UploadingClient()

    with photo_path.open("rb") as photo_file:
        media = types.InputMediaLivePhoto(_VIDEO_FILE_ID, photo=photo_file)
        result = await media.write(client=client)

    assert result == raw.types.InputMediaPhoto(
        id=_UPLOADED_PHOTO,
        live_photo=True,
        video=_VIDEO_FROM_FILE_ID,
    )

    assert client.saved == [
        _SavedFile(
            path=photo_file,
            progress=None,
            progress_args=(),
        ),
    ]


async def test_live_photo_write_uploads_an_open_video_file(tmp_path: Path) -> None:
    # `.mov` rather than `.mp4`: the mime type then differs from the `video/mp4` fallback,
    #  so the test also fails if the file's `.name` is never read.
    video_path: Path = tmp_path / "video.mov"
    video_path.write_bytes(b"video")
    client = _UploadingClient()

    with video_path.open("rb") as video_file:
        media = types.InputMediaLivePhoto(video_file, photo=_PHOTO_FILE_ID)
        result = await media.write(client=client)

    assert result == raw.types.InputMediaPhoto(
        id=_PHOTO_FROM_FILE_ID,
        live_photo=True,
        video=_UPLOADED_VIDEO,
    )

    assert client.queries == [
        raw.functions.messages.UploadMedia(
            peer=raw.types.InputPeerSelf(),
            media=raw.types.InputMediaUploadedDocument(
                mime_type="video/quicktime",
                file=raw.types.InputFile(
                    id=1,
                    parts=1,
                    name="upload",
                    md5_checksum="",
                ),
                attributes=[
                    raw.types.DocumentAttributeVideo(
                        duration=0,
                        w=0,
                        h=0,
                    ),
                ],
            ),
        ),
    ]


@pytest.mark.parametrize(
    ("media", "photo"),
    [
        pytest.param("https://example.com/a.mp4", _PHOTO_FILE_ID, id="video-url"),
        pytest.param(_VIDEO_FILE_ID, "http://example.com/a.jpg", id="photo-url"),
    ],
)
async def test_live_photo_write_rejects_a_url(
    *,
    media: str,
    photo: str,
) -> None:
    client = _UploadingClient()

    with pytest.raises(ValueError, match="A live photo can't be sent from a URL"):
        await types.InputMediaLivePhoto(media, photo=photo).write(client=client)

    assert client.saved == []


@pytest.mark.parametrize(
    ("media", "photo", "message"),
    [
        pytest.param(
            _PHOTO_FILE_ID,
            _PHOTO_FILE_ID,
            "Expected VIDEO, got PHOTO",
            id="photo-as-video",
        ),
        pytest.param(
            _VIDEO_FILE_ID,
            _VIDEO_FILE_ID,
            "Expected PHOTO, got VIDEO",
            id="video-as-photo",
        ),
    ],
)
async def test_live_photo_write_rejects_a_file_id_of_the_wrong_type(
    *,
    media: str,
    photo: str,
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        await types.InputMediaLivePhoto(media, photo=photo).write(client=None)
