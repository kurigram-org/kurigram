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

from typing import TYPE_CHECKING, Final, NoReturn

import pytest

from pyrogram import Client, raw, types
from pyrogram.errors import PeerIdInvalid
from pyrogram.file_id import FileId, FileType, ThumbnailSource

if TYPE_CHECKING:
    from pathlib import Path

    from ..conftest import Capture

_CALLBACK_QUERY_REPLY: Final[types.EphemeralMessageParameters] = types.EphemeralMessageParameters(
    callback_query_id="1"
)


async def _refuse_peer(peer_id: int | str) -> raw.base.InputPeer:
    """Stands in for `resolve_peer` on a chat the bot never met, such as an inline message's."""
    raise PeerIdInvalid


async def test_a_receiverless_reply_uploads_its_cover_in_the_bots_own_chat(
    client: Client,
    capture: Capture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(client, "resolve_peer", _refuse_peer)

    query = await capture(
        client.send_video(
            chat_id="unknown_chat",
            video="https://example.com/a.mp4",
            video_cover="https://example.com/a.jpg",
            ephemeral_message_parameters=_CALLBACK_QUERY_REPLY,
        )
    )

    # `repr`, since `TLObject.__eq__` reads only the left side's fields: a field-less
    #  `InputPeerSelf()` equals `None` (`pyrogram/raw/core/tl_object.py:88`).
    assert repr(query) == repr(
        raw.functions.messages.UploadMedia(
            peer=raw.types.InputPeerSelf(),
            media=raw.types.InputMediaPhotoExternal(url="https://example.com/a.jpg"),
        )
    )


async def test_a_receiverless_reply_with_a_cover_leaves_chat_id_unresolved(
    client: Client,
    capture: Capture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(client, "resolve_peer", _refuse_peer)

    cover = FileId(
        file_type=FileType.PHOTO,
        dc_id=2,
        media_id=1,
        access_hash=2,
        file_reference=b"ref",
        thumbnail_source=ThumbnailSource.THUMBNAIL,
        thumbnail_file_type=FileType.PHOTO,
        thumbnail_size="x",
        volume_id=0,
        local_id=0,
    ).encode()

    query = await capture(
        client.send_video(
            chat_id="unknown_chat",
            video="https://example.com/a.mp4",
            video_cover=cover,
            ephemeral_message_parameters=_CALLBACK_QUERY_REPLY,
        )
    )

    assert isinstance(query, raw.functions.ephemeral.SendMessage)
    assert repr((query.peer, query.receiver_id, query.query_id)) == repr(
        (
            None,
            raw.types.InputUserEmpty(),
            1,
        )
    )


async def test_an_unknown_chat_fails_before_the_video_is_uploaded(
    client: Client,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    video: Path = tmp_path / "a.mp4"
    video.write_bytes(b"video")

    async def refuse_upload(
        path: Path | None,
        *,
        progress: None = None,
        progress_args: tuple[()] = (),
    ) -> NoReturn:
        pytest.fail("the video was uploaded before `chat_id` was resolved")

    monkeypatch.setattr(client, "resolve_peer", _refuse_peer)
    monkeypatch.setattr(client, "save_file", refuse_upload)

    with pytest.raises(PeerIdInvalid):
        await client.send_video(
            chat_id="unknown_chat",
            video=video,
        )
