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
from pyrogram.methods.users.get_common_chats import GetCommonChats


class CommonChatsAnswerer(GetCommonChats):
    """A client whose `messages.getCommonChats` answers with the given chats."""

    def __init__(self, raw_chats: list[raw.base.Chat]) -> None:
        self._raw_chats = raw_chats

    async def resolve_peer(self, peer_id: int | str) -> raw.types.InputPeerUser:
        return raw.types.InputPeerUser(
            user_id=7,
            access_hash=0,
        )

    async def invoke(
        self,
        query: raw.functions.messages.GetCommonChats,
    ) -> raw.types.messages.Chats:
        return raw.types.messages.Chats(chats=self._raw_chats)


@pytest.mark.asyncio
async def test_a_chat_this_account_can_no_longer_see_is_left_out() -> None:
    # The server answers `chatEmpty` for a chat the account has lost access to, and parsing it
    #  gives `None`. Kept in the list, that `None` crashed the caller's loop on `chat.title`.
    client = cast(
        "pyrogram.Client",
        CommonChatsAnswerer(
            [
                raw.types.ChatEmpty(id=41),
                raw.types.Chat(
                    id=42,
                    title="Group 42",
                    photo=raw.types.ChatPhotoEmpty(),
                    participants_count=2,
                    date=0,
                    version=1,
                ),
            ]
        ),
    )

    chats = await client.get_common_chats(7)

    assert [chat.id for chat in chats] == [-42]
