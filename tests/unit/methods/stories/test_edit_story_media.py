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

from pyrogram import raw

from .conftest import (
    STORY_FILE_NAME,
    UPLOADED_STORY_FILE,
    FakeClient,
    InvokeCalled,
    StoryMediaFactory,
)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "in_memory",
    [pytest.param(False, id="from-disk"), pytest.param(True, id="in-memory")],
)
async def test_supports_streaming_reaches_the_media_whichever_branch_built_it(
    story_client: FakeClient,
    story_media: StoryMediaFactory,
    *,
    in_memory: bool,
) -> None:
    # Same omission as the disk branch of `send_story`: a replacement video uploaded from
    #  a path was posted non-streamable however the parameter was set.
    with pytest.raises(InvokeCalled) as exc_info:
        await story_client.edit_story_media(
            chat_id=7,
            story_id=1,
            media=story_media(in_memory=in_memory),
            supports_streaming=True,
        )

    assert exc_info.value.query.media == raw.types.InputMediaUploadedDocument(
        mime_type="video/mp4",
        file=UPLOADED_STORY_FILE,
        attributes=[
            raw.types.DocumentAttributeVideo(
                supports_streaming=True,
                duration=0,
                w=0,
                h=0,
            ),
            raw.types.DocumentAttributeFilename(file_name=STORY_FILE_NAME),
        ],
    )
