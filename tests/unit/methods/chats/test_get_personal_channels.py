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

from typing import cast

import pytest

import pyrogram
from pyrogram import raw
from pyrogram.methods.chats.get_personal_channels import GetPersonalChannels
from tests.unit.raw_chats import raw_channel


class AdminedChannelsAnswerer(GetPersonalChannels):
    """A client whose `channels.getAdminedPublicChannels` answers with the given chats."""

    def __init__(self, raw_chats: list[raw.base.Chat]) -> None:
        self._raw_chats = raw_chats

    async def invoke(
        self,
        query: raw.functions.channels.GetAdminedPublicChannels,
    ) -> raw.types.messages.Chats:
        return raw.types.messages.Chats(chats=self._raw_chats)


@pytest.mark.asyncio
async def test_a_channel_this_account_can_no_longer_see_is_left_out() -> None:
    client = cast(
        "pyrogram.Client",
        AdminedChannelsAnswerer([raw.types.ChatEmpty(id=41), raw_channel(99)]),
    )

    chats = await client.get_personal_channels()

    assert chats is not None
    assert [chat.id for chat in chats] == [-1000000000099]


@pytest.mark.asyncio
async def test_no_channel_but_empty_ones_gives_none() -> None:
    client = cast("pyrogram.Client", AdminedChannelsAnswerer([raw.types.ChatEmpty(id=41)]))

    assert await client.get_personal_channels() is None
