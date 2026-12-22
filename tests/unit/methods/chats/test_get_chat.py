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

import datetime as dt
import re
from typing import Final

import pytest

from pyrogram import enums, raw, types
from pyrogram.methods.chats.get_chat import GetChat

_CHANNEL_ID: Final[int] = 42

# `utils.get_channel_id(1)`: channel-space ids are the raw id below `-10**12`.
_COMMUNITY_CHAT_ID: Final[int] = -1000000000001

_COMMUNITY: Final[raw.types.Community] = raw.types.Community(
    id=1,
    title="Community",
    photo=raw.types.ChatPhotoEmpty(),
    date=1_700_000_000,
    access_hash=2,
)

_INVITE_LINK_RE: Final[re.Pattern[str]] = re.compile(
    r"^(?:https?://)?(?:www\.)?(?:t(?:elegram)?\.(?:org|me|dog)/(?:joinchat/|\+))([\w-]+)$"
)


class FakeClient(GetChat):
    """A client whose `channels.GetChannels` answers with a sliced result."""

    INVITE_LINK_RE: Final[re.Pattern[str]] = _INVITE_LINK_RE

    async def resolve_peer(
        self,
        peer_id: int | str,
    ) -> raw.types.InputPeerChannel:
        return raw.types.InputPeerChannel(
            channel_id=_CHANNEL_ID,
            access_hash=0,
        )

    async def invoke(
        self,
        query: raw.functions.channels.GetChannels,
    ) -> raw.types.messages.ChatsSlice:
        return raw.types.messages.ChatsSlice(
            count=1,
            chats=[
                raw.types.Channel(
                    id=_CHANNEL_ID,
                    title="Channel 42",
                    photo=raw.types.ChatPhotoEmpty(),
                    date=0,
                    usernames=[],
                    restriction_reason=[],
                )
            ],
        )


@pytest.mark.asyncio
async def test_a_sliced_channel_result_is_resolved() -> None:
    # `GetChannels` and `GetChats` can answer with `messages.Chats` or
    #  `messages.ChatsSlice`: the code only special-cased the former and fell back to
    #  subscripting the raw response itself, which raised `TypeError` for
    #  `messages.ChatsSlice` (its chats live under `.chats`, as on `messages.Chats`).
    chat = await FakeClient().get_chat(
        -_CHANNEL_ID,
        force_full=False,
    )

    assert chat.id == -1000000000000 - _CHANNEL_ID
    assert chat.title == "Channel 42"


class FakeCommunityInviteClient(GetChat):
    """A client already in `_COMMUNITY`, which only resolves its chat id."""

    INVITE_LINK_RE: Final[re.Pattern[str]] = _INVITE_LINK_RE

    async def fetch_peers(
        self,
        peers: list[raw.base.Chat],
    ) -> None:
        pass

    async def resolve_peer(
        self,
        peer_id: int | str,
    ) -> raw.types.InputPeerChannel:
        if peer_id != _COMMUNITY_CHAT_ID:
            raise LookupError(f"resolved {peer_id!r} instead of the community chat id")

        return raw.types.InputPeerChannel(
            channel_id=_COMMUNITY.id,
            access_hash=_COMMUNITY.access_hash,
        )

    async def invoke(
        self,
        query: raw.functions.messages.CheckChatInvite | raw.functions.channels.GetChannels,
    ) -> raw.types.ChatInviteAlready | raw.types.messages.Chats:
        if isinstance(query, raw.functions.messages.CheckChatInvite):
            return raw.types.ChatInviteAlready(chat=_COMMUNITY)

        return raw.types.messages.Chats(chats=[_COMMUNITY])


# The link used to reach `resolve_peer` as is, which sent it to `contacts.ResolveUsername`.
@pytest.mark.asyncio
async def test_an_invite_link_to_a_joined_community_returns_the_community() -> None:
    chat = await FakeCommunityInviteClient().get_chat(
        "https://t.me/+AAAAAAAAAAAAAAAA",
        force_full=False,
    )

    assert chat == types.Chat(
        id=_COMMUNITY_CHAT_ID,
        type=enums.ChatType.COMMUNITY,
        title="Community",
        community=types.Community(
            id=_COMMUNITY_CHAT_ID,
            have_access=True,
            name="Community",
            date=dt.datetime.fromtimestamp(1_700_000_000),
            status=types.CommunityMemberStatusMember(),
            raw=_COMMUNITY,
        ),
        raw=_COMMUNITY,
    )
