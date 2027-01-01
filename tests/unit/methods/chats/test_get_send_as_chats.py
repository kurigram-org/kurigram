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
from pyrogram.methods.chats.get_send_as_chats import GetSendAsChats
from tests.unit.raw_chats import raw_channel, raw_user


class SendAsAnswerer(GetSendAsChats):
    """A client whose `channels.getSendAs` answers with the given peers, users and chats."""

    def __init__(self, answer: raw.types.channels.SendAsPeers) -> None:
        self._answer = answer

    async def resolve_peer(self, peer_id: int | str) -> raw.types.InputPeerChannel:
        return raw.types.InputPeerChannel(
            channel_id=99,
            access_hash=0,
        )

    async def invoke(
        self,
        query: raw.functions.channels.GetSendAs,
    ) -> raw.types.channels.SendAsPeers:
        return self._answer


@pytest.mark.asyncio
async def test_each_peer_is_looked_up_among_the_users_or_the_chats_by_its_kind() -> None:
    # A `peerUser` names an entry of `users` and a `peerChannel` one of `chats`, and the empty
    #  ones Telegram answers for a peer this account cannot see are left out of the list.
    answer = raw.types.channels.SendAsPeers(
        peers=[
            raw.types.SendAsPeer(peer=raw.types.PeerUser(user_id=7)),
            raw.types.SendAsPeer(peer=raw.types.PeerUser(user_id=8)),
            raw.types.SendAsPeer(peer=raw.types.PeerChannel(channel_id=99)),
        ],
        chats=[raw_channel(99)],
        users=[raw_user(7), raw.types.UserEmpty(id=8)],
    )

    client = cast("pyrogram.Client", SendAsAnswerer(answer))

    chats = await client.get_send_as_chats(-1000000000099)

    assert [chat.id for chat in chats] == [7, -1000000000099]
