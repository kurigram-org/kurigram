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
_CHANNEL_SPACE_CHAT_ID: Final[int] = -1000000000001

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

_HASHLESS_COMMUNITY_FORBIDDEN: Final[raw.types.CommunityForbidden] = raw.types.CommunityForbidden(
    id=1,
    title="Community",
)

_CHANNEL_FORBIDDEN: Final[raw.types.ChannelForbidden] = raw.types.ChannelForbidden(
    id=1,
    title="Channel",
    access_hash=2,
)

_CHAT_FORBIDDEN: Final[raw.types.ChatForbidden] = raw.types.ChatForbidden(
    id=1,
    title="Group",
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


class FakeJoinedChatInviteClient(GetChat):
    """A client already in the chat it is given, which only resolves that chat's id.

    A chat the account was removed from answers nothing but `CheckChatInvite`, since
    there is nothing left to fetch and it may have no `access_hash` to fetch it with.
    """

    INVITE_LINK_RE: Final[re.Pattern[str]] = pyrogram.Client.INVITE_LINK_RE

    def __init__(
        self,
        *,
        chat: raw.base.Chat,
        chat_id: int,
    ) -> None:
        self._chat = chat
        self._chat_id = chat_id
        self._is_forbidden = isinstance(
            chat,
            (raw.types.ChatForbidden, raw.types.ChannelForbidden, raw.types.CommunityForbidden),
        )

    async def fetch_peers(
        self,
        peers: list[raw.base.Chat],
    ) -> None:
        pass

    async def resolve_peer(
        self,
        peer_id: int | str,
    ) -> raw.types.InputPeerChannel:
        if self._is_forbidden or peer_id != self._chat_id:
            raise LookupError(f"resolved {peer_id!r} for {type(self._chat).__name__}")

        return raw.types.InputPeerChannel(
            channel_id=self._chat.id,
            access_hash=self._chat.access_hash,
        )

    async def invoke(
        self,
        query: raw.functions.messages.CheckChatInvite | raw.functions.channels.GetChannels,
    ) -> raw.types.ChatInviteAlready | raw.types.messages.Chats:
        if isinstance(query, raw.functions.messages.CheckChatInvite):
            return raw.types.ChatInviteAlready(chat=self._chat)

        if self._is_forbidden:
            raise LookupError(f"sent {type(query).__name__} for {type(self._chat).__name__}")

        return raw.types.messages.Chats(chats=[self._chat])


# The link used to reach `resolve_peer` as is, which sent it to `contacts.ResolveUsername`.
@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("chat", "expected"),
    [
        pytest.param(
            _COMMUNITY,
            types.Chat(
                id=_CHANNEL_SPACE_CHAT_ID,
                type=enums.ChatType.COMMUNITY,
                title="Community",
                community=types.Community(
                    id=_CHANNEL_SPACE_CHAT_ID,
                    have_access=True,
                    name="Community",
                    date=dt.datetime.fromtimestamp(1_700_000_000),
                    status=types.CommunityMemberStatusMember(),
                    raw=_COMMUNITY,
                ),
                raw=_COMMUNITY,
            ),
            id="community",
        ),
        pytest.param(
            _COMMUNITY_FORBIDDEN,
            types.Chat(
                id=_CHANNEL_SPACE_CHAT_ID,
                type=enums.ChatType.COMMUNITY,
                title="Community",
                is_banned=True,
                community=types.Community(
                    id=_CHANNEL_SPACE_CHAT_ID,
                    have_access=False,
                    name="Community",
                    raw=_COMMUNITY_FORBIDDEN,
                ),
                raw=_COMMUNITY_FORBIDDEN,
            ),
            id="community-forbidden",
        ),
        pytest.param(
            _HASHLESS_COMMUNITY_FORBIDDEN,
            types.Chat(
                id=_CHANNEL_SPACE_CHAT_ID,
                type=enums.ChatType.COMMUNITY,
                title="Community",
                is_banned=True,
                community=types.Community(
                    id=_CHANNEL_SPACE_CHAT_ID,
                    have_access=False,
                    name="Community",
                    raw=_HASHLESS_COMMUNITY_FORBIDDEN,
                ),
                raw=_HASHLESS_COMMUNITY_FORBIDDEN,
            ),
            id="community-forbidden-no-access-hash",
        ),
        pytest.param(
            _CHANNEL_FORBIDDEN,
            types.Chat(
                id=_CHANNEL_SPACE_CHAT_ID,
                type=enums.ChatType.CHANNEL,
                title="Channel",
                is_banned=True,
                raw=_CHANNEL_FORBIDDEN,
            ),
            id="channel-forbidden",
        ),
        pytest.param(
            _CHAT_FORBIDDEN,
            types.Chat(
                id=-1,
                type=enums.ChatType.GROUP,
                title="Group",
                is_banned=True,
                raw=_CHAT_FORBIDDEN,
            ),
            id="chat-forbidden",
        ),
    ],
)
async def test_an_invite_link_to_a_joined_chat_returns_the_chat(
    *,
    chat: raw.base.Chat,
    expected: types.Chat,
) -> None:
    client = FakeJoinedChatInviteClient(
        chat=chat,
        chat_id=expected.id,
    )

    assert await client.get_chat("https://t.me/+AAAAAAAAAAAAAAAA", force_full=False) == expected
