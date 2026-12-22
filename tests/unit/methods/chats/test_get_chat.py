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
from typing import TYPE_CHECKING, Final

import pytest

import pyrogram
from pyrogram import enums, raw, types
from pyrogram.methods.chats.get_chat import GetChat

if TYPE_CHECKING:
    import re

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

_COMMUNITY_FORBIDDEN: Final[raw.types.CommunityForbidden] = raw.types.CommunityForbidden(
    id=1,
    title="Community",
    access_hash=2,
)


class FakeClient(GetChat):
    """A client whose `channels.GetChannels` answers with a sliced result."""

    INVITE_LINK_RE: Final[re.Pattern[str]] = pyrogram.Client.INVITE_LINK_RE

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
    """A client already in the community it is given, which only resolves its chat id."""

    INVITE_LINK_RE: Final[re.Pattern[str]] = pyrogram.Client.INVITE_LINK_RE

    def __init__(
        self,
        *,
        community: raw.types.Community | raw.types.CommunityForbidden,
    ) -> None:
        self._community = community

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
            channel_id=self._community.id,
            access_hash=self._community.access_hash,
        )

    async def invoke(
        self,
        query: raw.functions.messages.CheckChatInvite | raw.functions.channels.GetChannels,
    ) -> raw.types.ChatInviteAlready | raw.types.messages.Chats:
        if isinstance(query, raw.functions.messages.CheckChatInvite):
            return raw.types.ChatInviteAlready(chat=self._community)

        return raw.types.messages.Chats(chats=[self._community])


# The link used to reach `resolve_peer` as is, which sent it to `contacts.ResolveUsername`.
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("community", "expected"),
    [
        pytest.param(
            _COMMUNITY,
            types.Chat(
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
            ),
            id="member",
        ),
        pytest.param(
            _COMMUNITY_FORBIDDEN,
            types.Chat(
                id=_COMMUNITY_CHAT_ID,
                type=enums.ChatType.COMMUNITY,
                title="Community",
                is_banned=True,
                community=types.Community(
                    id=_COMMUNITY_CHAT_ID,
                    have_access=False,
                    name="Community",
                    raw=_COMMUNITY_FORBIDDEN,
                ),
                raw=_COMMUNITY_FORBIDDEN,
            ),
            id="forbidden",
        ),
    ],
)
async def test_an_invite_link_to_a_joined_community_returns_the_community(
    *,
    community: raw.types.Community | raw.types.CommunityForbidden,
    expected: types.Chat,
) -> None:
    chat = await FakeCommunityInviteClient(community=community).get_chat(
        "https://t.me/+AAAAAAAAAAAAAAAA",
        force_full=False,
    )

    assert chat == expected
