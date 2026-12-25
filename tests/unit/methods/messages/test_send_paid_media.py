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

from typing import Protocol

import pytest

from pyrogram import types
from tests.unit.conftest import InvokeCalled, UploadRecorder


class _PaidMediaFactory(Protocol):
    def __call__(self, local_file: str, /) -> types.InputMediaPhoto | types.InputMediaVideo: ...


@pytest.mark.parametrize(
    "build_media",
    [
        pytest.param(types.InputMediaPhoto, id="photo"),
        pytest.param(types.InputMediaVideo, id="video"),
        pytest.param(
            lambda local_file: types.InputMediaVideo("not-a-local-path", video_cover=local_file),
            id="video-cover",
        ),
    ],
)
async def test_a_local_paid_media_file_is_uploaded(
    upload_recorder: UploadRecorder,
    local_file: str,
    *,
    build_media: _PaidMediaFactory,
) -> None:
    with pytest.raises(InvokeCalled):
        await upload_recorder.send_paid_media(
            chat_id=7,
            stars_amount=1,
            media=[build_media(local_file)],
        )

    assert upload_recorder.uploaded == [local_file]
