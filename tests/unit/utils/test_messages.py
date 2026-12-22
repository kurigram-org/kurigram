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

from typing import Final

import pytest

import pyrogram
from pyrogram import raw, utils

_GROUP_ID: Final[int] = 7
_BOT_ID: Final[int] = 9


@pytest.mark.parametrize(
    ("listed_bot", "expected"),
    [
        pytest.param(raw.types.UserEmpty(id=_BOT_ID), None, id="user-empty"),
        pytest.param(
            raw.types.User(
                id=_BOT_ID,
                first_name="Bot",
                access_hash=0,
            ),
            "Bot",
            id="user",
        ),
    ],
)
@pytest.mark.asyncio
async def test_a_via_bot_answered_as_user_empty_is_left_out(
    listed_bot: raw.base.User,
    *,
    expected: str | None,
) -> None:
    # A method answer listing `userEmpty` reached `User._parse`, which raises
    #  `EmptyObjectError` for it, so the whole call failed where `main` gave `via_bot=None`.
    client = pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )

    answer = raw.types.messages.Messages(
        messages=[
            raw.types.Message(
                id=1,
                peer_id=raw.types.PeerChat(chat_id=_GROUP_ID),
                date=1,
                message="",
                via_bot_id=_BOT_ID,
            ),
        ],
        topics=[],
        chats=[
            raw.types.Chat(
                id=_GROUP_ID,
                title="Group",
                photo=raw.types.ChatPhotoEmpty(),
                participants_count=2,
                date=1,
                version=1,
            ),
        ],
        users=[listed_bot],
    )

    [message] = await utils.parse_messages(client, answer, replies=0)

    assert (message.via_bot.first_name if message.via_bot else None) == expected
