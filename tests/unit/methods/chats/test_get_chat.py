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

import re
from typing import Final

import pytest

from pyrogram import raw
from pyrogram.errors import PeerIdInvalid
from pyrogram.methods.chats.get_chat import GetChat
from pyrogram.methods.chats.get_chats import GetChats
from pyrogram.types import Chat

_CHANNEL_ID: Final = 42


class FakeClient(GetChat, GetChats):
    """A client whose channels.GetChannels answers with the given chats, sliced."""

    INVITE_LINK_RE = re.compile(
        r"^(?:https?://)?(?:www\.)?(?:t(?:elegram)?\.(?:org|me|dog)/(?:joinchat/|\+))([\w-]+)$"
    )

    def __init__(self, chats: list[raw.base.Chat]) -> None:
        self._chats = chats

    async def resolve_peer(self, peer_id):
        return raw.types.InputPeerChannel(channel_id=_CHANNEL_ID, access_hash=0)

    async def invoke(
        self, query: raw.functions.channels.GetChannels
    ) -> raw.types.messages.ChatsSlice:
        return raw.types.messages.ChatsSlice(
            count=len(self._chats),
            chats=self._chats,
        )


def a_channel() -> raw.types.Channel:
    return raw.types.Channel(
        id=_CHANNEL_ID,
        title="Channel 42",
        photo=raw.types.ChatPhotoEmpty(),
        date=0,
        usernames=[],
        restriction_reason=[],
    )


@pytest.mark.asyncio
async def test_a_sliced_channel_result_is_resolved() -> None:
    # GetChannels/GetChats can answer with either messages.Chats or
    #  messages.ChatsSlice: the code only special-cased the former and fell back to
    #  subscripting the raw response itself, which crashed with TypeError for
    #  ChatsSlice (it isn't a list; the chats live under its `.chats` attribute,
    #  same as on messages.Chats).
    chat = await FakeClient([a_channel()]).get_chat(-_CHANNEL_ID, force_full=False)

    assert chat.id == -1000000000000 - _CHANNEL_ID
    assert chat.title == "Channel 42"


@pytest.mark.asyncio
async def test_a_chat_this_account_can_no_longer_see_raises() -> None:
    # `chatEmpty` is what the server answers for a chat the account has lost access to, and
    #  `Chat._parse_chat()` turns it into `None`. The caller asked about one chat, so there is
    #  nothing to hand back and nothing it could do with a `None` but carry it until it crashes.
    with pytest.raises(PeerIdInvalid) as raised:
        await FakeClient([raw.types.ChatEmpty(id=_CHANNEL_ID)]).get_chat(
            -_CHANNEL_ID,
            force_full=False,
        )

    assert raised.value.value == -_CHANNEL_ID


class FullAnswerer(GetChat, GetChats):
    """A client that resolves to one given peer and answers every call with the call itself."""

    INVITE_LINK_RE: Final[re.Pattern[str]] = FakeClient.INVITE_LINK_RE

    def __init__(self, peer: raw.base.InputPeer) -> None:
        self._peer = peer

    async def resolve_peer(self, peer_id: int | str) -> raw.base.InputPeer:
        return self._peer

    async def invoke(self, query: raw.core.TLObject) -> raw.core.TLObject:
        return query


async def answer_unparsed(
    client: GetChat,
    chat_full: raw.core.TLObject,
) -> raw.core.TLObject:
    return chat_full


@pytest.mark.parametrize(
    ("peer", "query_type"),
    [
        pytest.param(
            raw.types.InputPeerChannel(
                channel_id=_CHANNEL_ID,
                access_hash=0,
            ),
            raw.functions.channels.GetFullChannel,
            id="channel",
        ),
        pytest.param(
            raw.types.InputPeerUser(
                user_id=7,
                access_hash=0,
            ),
            raw.functions.users.GetFullUser,
            id="user",
        ),
        pytest.param(raw.types.InputPeerSelf(), raw.functions.users.GetFullUser, id="self"),
        pytest.param(
            raw.types.InputPeerChat(chat_id=_CHANNEL_ID),
            raw.functions.messages.GetFullChat,
            id="basic-group",
        ),
    ],
)
@pytest.mark.asyncio
async def test_full_information_is_asked_for_one_chat_at_a_time(
    monkeypatch: pytest.MonkeyPatch,
    peer: raw.base.InputPeer,
    query_type: type[raw.core.TLObject],
) -> None:
    # Only `force_full=False` goes through `get_chats()`; the default asks for the full chat of
    #  the one peer. Sending that default through the batch too answered a chat without its full
    #  fields, and nothing failed.
    monkeypatch.setattr(Chat, "_parse_full", answer_unparsed)

    answer = await FullAnswerer(peer).get_chat("chat")

    assert type(answer) is query_type


@pytest.mark.parametrize(
    ("peer", "expected"),
    [
        pytest.param(
            raw.types.InputPeerChannelFromMessage(
                peer=raw.types.InputPeerChat(chat_id=1),
                msg_id=2,
                channel_id=_CHANNEL_ID,
            ),
            raw.functions.channels.GetFullChannel(
                channel=raw.types.InputChannelFromMessage(
                    peer=raw.types.InputPeerChat(chat_id=1),
                    msg_id=2,
                    channel_id=_CHANNEL_ID,
                ),
            ),
            id="channel-from-message",
        ),
        pytest.param(
            raw.types.InputPeerUserFromMessage(
                peer=raw.types.InputPeerChat(chat_id=1),
                msg_id=2,
                user_id=7,
            ),
            raw.functions.users.GetFullUser(
                id=raw.types.InputUserFromMessage(
                    peer=raw.types.InputPeerChat(chat_id=1),
                    msg_id=2,
                    user_id=7,
                ),
            ),
            id="user-from-message",
        ),
    ],
)
@pytest.mark.asyncio
async def test_full_information_of_a_peer_met_in_a_message(
    monkeypatch: pytest.MonkeyPatch,
    peer: raw.base.InputPeer,
    expected: raw.core.TLObject,
) -> None:
    # A peer known only from a message resolves to its `InputPeer...FromMessage` form, which the
    #  full calls do not take: they want `InputChannel` and `InputUser`. Sending it as is fell into
    #  the basic group branch and crashed on `peer.chat_id`.
    monkeypatch.setattr(Chat, "_parse_full", answer_unparsed)

    answer = await FullAnswerer(peer).get_chat("chat")

    assert answer.write() == expected.write()
