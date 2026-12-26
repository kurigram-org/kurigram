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

from typing import TYPE_CHECKING, Final

import pytest

from pyrogram import Client, raw, types
from pyrogram.errors import PeerIdInvalid
from pyrogram.file_id import FileId, FileType, ThumbnailSource

if TYPE_CHECKING:
    from ..conftest import Capture

_PHOTO_FILE_ID: Final[str] = FileId(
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

_CALLBACK_QUERY_REPLY: Final[types.EphemeralMessageParameters] = types.EphemeralMessageParameters(
    callback_query_id="1"
)


async def _refuse_peer(peer_id: int | str) -> raw.base.InputPeer:
    """Stands in for `resolve_peer` on a chat the bot never met, such as an inline message's."""
    raise PeerIdInvalid


def _file_id(file_type: FileType) -> str:
    return FileId(
        file_type=file_type,
        dc_id=2,
        media_id=3,
        access_hash=4,
        file_reference=b"ref",
    ).encode()


_SEND_METHODS: Final[pytest.MarkDecorator] = pytest.mark.parametrize(
    ("method_name", "arguments"),
    [
        pytest.param("send_message", {"text": "hi"}, id="message"),
        pytest.param(
            "send_rich_message",
            {"rich_message": types.InputRichMessage(html="<b>hi</b>")},
            id="rich-message",
        ),
        pytest.param(
            "send_contact",
            {
                "phone_number": "+10000000000",
                "first_name": "Ann",
            },
            id="contact",
        ),
        pytest.param(
            "send_location",
            {
                "latitude": 1.0,
                "longitude": 2.0,
            },
            id="location",
        ),
        pytest.param(
            "send_venue",
            {
                "latitude": 1.0,
                "longitude": 2.0,
                "title": "Cafe",
                "address": "Main street",
            },
            id="venue",
        ),
        pytest.param("send_photo", {"photo": "https://example.com/a.jpg"}, id="photo"),
        pytest.param(
            "send_animation",
            {"animation": "https://example.com/a.gif"},
            id="animation",
        ),
        pytest.param("send_audio", {"audio": "https://example.com/a.mp3"}, id="audio"),
        pytest.param(
            "send_document",
            {"document": "https://example.com/a.pdf"},
            id="document",
        ),
        pytest.param(
            "send_sticker",
            {"sticker": "https://example.com/a.webp"},
            id="sticker",
        ),
        pytest.param("send_video", {"video": "https://example.com/a.mp4"}, id="video"),
        pytest.param("send_voice", {"voice": "https://example.com/a.ogg"}, id="voice"),
        pytest.param(
            "send_video_note",
            {"video_note": _file_id(FileType.VIDEO_NOTE)},
            id="video-note",
        ),
        pytest.param(
            "send_live_photo",
            {
                "live_photo": _file_id(FileType.VIDEO),
                "photo": _PHOTO_FILE_ID,
            },
            id="live-photo",
        ),
    ],
)


async def test_a_callback_query_reply_is_sent_to_no_chat_and_an_empty_receiver(
    client: Client,
    capture: Capture,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(client, "rnd_id", lambda: 1)
    monkeypatch.setattr(client, "resolve_peer", _refuse_peer)

    query = await capture(
        client.send_message(
            chat_id="unknown_chat",
            text="hi",
            ephemeral_message_parameters=_CALLBACK_QUERY_REPLY,
        )
    )

    # `repr`, since `TLObject.__eq__` reads only the left side's fields: a field-less
    #  `InputUserEmpty()` equals `None` (`pyrogram/raw/core/tl_object.py:88`).
    assert repr(query) == repr(
        raw.functions.ephemeral.SendMessage(
            receiver_id=raw.types.InputUserEmpty(),
            random_id=1,
            query_id=1,
            message="hi",
        )
    )


@_SEND_METHODS
async def test_every_send_method_takes_a_callback_query_reply_without_a_receiver(
    client: Client,
    capture: Capture,
    monkeypatch: pytest.MonkeyPatch,
    *,
    method_name: str,
    arguments: dict[str, str | float | types.InputRichMessage],
) -> None:
    monkeypatch.setattr(client, "resolve_peer", _refuse_peer)

    query = await capture(
        getattr(client, method_name)(
            chat_id="unknown_chat",
            ephemeral_message_parameters=_CALLBACK_QUERY_REPLY,
            **arguments,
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


@_SEND_METHODS
async def test_every_send_method_sends_to_the_chat_and_the_receiver_given(
    client: Client,
    capture: Capture,
    monkeypatch: pytest.MonkeyPatch,
    *,
    method_name: str,
    arguments: dict[str, str | float | types.InputRichMessage],
) -> None:
    async def resolve_user(peer_id: int | str) -> raw.types.InputPeerUser:
        return raw.types.InputPeerUser(
            user_id=int(peer_id),
            access_hash=0,
        )

    monkeypatch.setattr(client, "resolve_peer", resolve_user)

    query = await capture(
        getattr(client, method_name)(
            chat_id=7,
            ephemeral_message_parameters=types.EphemeralMessageParameters(receiver_user_id=42),
            **arguments,
        )
    )

    assert isinstance(query, raw.functions.ephemeral.SendMessage)
    assert repr((query.peer, query.receiver_id, query.query_id)) == repr(
        (
            raw.types.InputPeerUser(
                user_id=7,
                access_hash=0,
            ),
            raw.types.InputPeerUser(
                user_id=42,
                access_hash=0,
            ),
            None,
        )
    )
