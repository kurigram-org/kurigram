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


"""What `Sticker._parse` builds from a raw sticker document."""

from __future__ import annotations as _annotations

from types import SimpleNamespace
from typing import TYPE_CHECKING, Final

import aiofiles
import pytest

from pyrogram import raw, types, utils
from pyrogram.file_id import FileId, FileType
from tests.unit.downloads import Downloader

if TYPE_CHECKING:
    from pathlib import Path

# Different sizes, so a download of the sticker in place of its effect ends short.
_STICKER_SIZE: Final[int] = 40_000
_EFFECT_SIZE: Final[int] = 120_000


async def _premium_sticker() -> types.Sticker:
    document = raw.types.Document(
        id=1,
        access_hash=2,
        file_reference=b"ref",
        date=0,
        mime_type="application/x-tgsticker",
        size=_STICKER_SIZE,
        dc_id=2,
        attributes=[],
        video_thumbs=[
            raw.types.VideoSize(
                type="f",
                w=512,
                h=512,
                size=_EFFECT_SIZE,
            ),
        ],
    )

    attribute = raw.types.DocumentAttributeSticker(
        alt="x",
        stickerset=raw.types.InputStickerSetEmpty(),
    )

    return await types.Sticker._parse(
        SimpleNamespace(fetch_stickers=False),
        document,
        {raw.types.DocumentAttributeSticker: attribute},
    )


async def test_the_premium_animation_file_id_points_at_the_effect() -> None:
    sticker = await _premium_sticker()

    assert sticker.premium_animation is not None
    assert sticker.premium_animation.file_size == _EFFECT_SIZE
    assert FileId.decode(sticker.premium_animation.file_id).thumbnail_size == "f"


async def test_the_premium_animation_downloads_the_effect(tmp_path: Path) -> None:
    animation = (await _premium_sticker()).premium_animation

    assert animation is not None

    effect: bytes = b"e" * _EFFECT_SIZE
    downloader = Downloader(b"s" * _STICKER_SIZE, thumbnails={"f": effect})
    packet = (
        FileId.decode(animation.file_id),
        str(tmp_path),
        "effect.tgs",
        False,
        animation.file_size,
        None,
        (),
    )

    file_path = await downloader.handle_download(packet)

    assert file_path is not None
    async with aiofiles.open(file_path, "rb") as file:
        assert await file.read() == effect


async def test_the_premium_animation_file_id_cannot_be_sent() -> None:
    sticker = await _premium_sticker()

    assert sticker.premium_animation is not None
    assert isinstance(
        utils.get_input_media_from_file_id(sticker.file_id, FileType.STICKER),
        raw.types.InputMediaDocument,
    )

    with pytest.raises(ValueError, match="can only be used for download"):
        utils.get_input_media_from_file_id(sticker.premium_animation.file_id)
