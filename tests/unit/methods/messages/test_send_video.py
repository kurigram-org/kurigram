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

from tests.unit.conftest import InvokeCalled, UploadRecorder


async def test_a_local_video_is_uploaded(
    upload_recorder: UploadRecorder,
    local_file: str,
) -> None:
    with pytest.raises(InvokeCalled):
        await upload_recorder.send_video(
            chat_id=7,
            video=local_file,
        )

    assert upload_recorder.uploaded == [local_file]


async def test_a_local_video_cover_is_uploaded_first(
    upload_recorder: UploadRecorder,
    local_file: str,
) -> None:
    with pytest.raises(InvokeCalled):
        await upload_recorder.send_video(
            chat_id=7,
            video="not-a-local-path",
            video_cover=local_file,
        )

    assert upload_recorder.uploaded == [local_file]
