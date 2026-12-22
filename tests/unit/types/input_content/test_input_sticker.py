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

import pytest

from pyrogram import enums, types
from tests.unit.conftest import InvokeCalled, UploadRecorder


async def test_a_local_sticker_is_uploaded(
    upload_recorder: UploadRecorder,
    local_file: str,
) -> None:
    sticker = types.InputSticker(
        sticker=local_file,
        format=enums.StickerFormat.STATIC,
        emoji_list=["\N{THUMBS UP SIGN}"],
    )

    with pytest.raises(InvokeCalled):
        await sticker.write(client=upload_recorder)

    assert upload_recorder.uploaded == [local_file]
