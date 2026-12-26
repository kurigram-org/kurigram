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

from pyrogram import raw

if TYPE_CHECKING:
    from pyrogram import Client
    from tests.unit.conftest import TelegramDouble

_USER: Final[raw.types.User] = raw.types.User(
    id=7,
    first_name="Alice",
)

_FIRST_ID: Final[int] = 10

_CAPTION: Final[str] = "\N{GRINNING FACE} bold link"
# Offsets count UTF-16 code units, so the emoji takes two of them.
_ENTITIES: Final[list[raw.base.MessageEntity]] = [
    raw.types.MessageEntityBold(
        offset=3,
        length=4,
    ),
    raw.types.MessageEntityTextUrl(
        offset=8,
        length=4,
        url="https://example.com/",
    ),
]


def _album_message(
    message_id: int,
    *,
    caption: str,
    entities: list[raw.base.MessageEntity] | None = None,
) -> raw.types.Message:
    return raw.types.Message(
        id=message_id,
        peer_id=raw.types.PeerUser(user_id=_USER.id),
        date=0,
        message=caption,
        entities=entities,
        grouped_id=1,
        media=raw.types.MessageMediaDocument(
            document=raw.types.Document(
                id=message_id,
                access_hash=0,
                file_reference=b"",
                date=0,
                mime_type="text/plain",
                size=1,
                dc_id=2,
                attributes=[raw.types.DocumentAttributeFilename(file_name="file.txt")],
            ),
        ),
    )


async def _copied_captions(
    client: Client,
    telegram: TelegramDouble,
    *,
    album: list[raw.types.Message],
    captions: list[str | None] | str | None = None,
) -> list[tuple[str, list[raw.base.MessageEntity] | None]]:
    telegram.answers[raw.functions.messages.GetMessages] = raw.types.messages.Messages(
        messages=album,
        chats=[],
        users=[_USER],
        topics=[],
    )

    await client.copy_media_group(
        chat_id=_USER.id,
        from_chat_id=_USER.id,
        message_id=_FIRST_ID,
        captions=captions,
    )

    sent = telegram.queries[-1]
    assert isinstance(sent, raw.functions.messages.SendMultiMedia)

    return [(media.message, media.entities or None) for media in sent.multi_media]


@pytest.mark.asyncio
async def test_a_kept_caption_keeps_its_formatting(
    scripted_client: Client,
    telegram: TelegramDouble,
) -> None:
    copied = await _copied_captions(
        scripted_client,
        telegram,
        album=[_album_message(_FIRST_ID, caption=_CAPTION, entities=_ENTITIES)],
    )

    assert copied == [(_CAPTION, _ENTITIES)]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "caption",
    [
        pytest.param("see __init__ and __main__", id="markdown"),
        pytest.param("wrap it in <b>tags</b>", id="html"),
    ],
)
async def test_a_kept_caption_is_not_parsed_as_markup(
    scripted_client: Client,
    telegram: TelegramDouble,
    caption: str,
) -> None:
    copied = await _copied_captions(
        scripted_client,
        telegram,
        album=[_album_message(_FIRST_ID, caption=caption)],
    )

    assert copied == [(caption, None)]


@pytest.mark.asyncio
async def test_a_list_replaces_keeps_and_removes_captions(
    scripted_client: Client,
    telegram: TelegramDouble,
) -> None:
    copied = await _copied_captions(
        scripted_client,
        telegram,
        album=[
            _album_message(_FIRST_ID + i, caption=_CAPTION, entities=_ENTITIES) for i in range(4)
        ],
        captions=["**new**", None, ""],
    )

    assert copied == [
        ("new", [raw.types.MessageEntityBold(offset=0, length=3)]),
        (_CAPTION, _ENTITIES),
        ("", None),
        # Past the end of the list, so the original caption stays.
        (_CAPTION, _ENTITIES),
    ]


@pytest.mark.asyncio
async def test_a_single_caption_goes_to_the_first_media_only(
    scripted_client: Client,
    telegram: TelegramDouble,
) -> None:
    copied = await _copied_captions(
        scripted_client,
        telegram,
        album=[
            _album_message(_FIRST_ID + i, caption=_CAPTION, entities=_ENTITIES) for i in range(2)
        ],
        captions="**new**",
    )

    assert copied == [
        ("new", [raw.types.MessageEntityBold(offset=0, length=3)]),
        ("", None),
    ]
