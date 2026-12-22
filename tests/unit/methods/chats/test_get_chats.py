#  Pyrogram - Telegram MTProto API Client Library for Python
#  Copyright (C) 2017-present Dan <https://github.com/delivrance>
#
#  This file is part of Pyrogram.
#
#  Pyrogram is free software: you can redistribute it and/or modify
#  it under the terms of the GNU Lesser General Public License as published
#  by the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  Pyrogram is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU Lesser General Public License for more details.
#
#  You should have received a copy of the GNU Lesser General Public License
#  along with Pyrogram.  If not, see <http://www.gnu.org/licenses/>.

from __future__ import annotations as _annotations

from typing import TYPE_CHECKING, cast

import pytest

import pyrogram
from pyrogram import raw
from pyrogram.methods.chats.get_chats import GetChats

if TYPE_CHECKING:
    from collections.abc import Sequence


class Answerer(GetChats):
    """A client that answers each of the three peer calls out of one pool of raw chats."""

    def __init__(
        self,
        peers: dict[int | str, raw.base.InputPeer],
        raw_chats: list[raw.base.Chat | raw.base.User],
    ) -> None:
        self._peers = peers
        self._raw_chats = raw_chats
        self._queries: list[raw.core.TLObject] = []

    @property
    def queries(self) -> Sequence[raw.core.TLObject]:
        return self._queries

    async def resolve_peer(self, peer_id: int | str) -> raw.base.InputPeer:
        return self._peers[peer_id]

    async def invoke(
        self,
        query: raw.core.TLObject,
    ) -> raw.types.messages.Chats | list[raw.base.Chat | raw.base.User]:
        self._queries.append(query)

        if isinstance(query, raw.functions.channels.GetChannels):
            return raw.types.messages.Chats(chats=_only(self._raw_chats, wanted=raw.types.Channel))

        if isinstance(query, raw.functions.messages.GetChats):
            return raw.types.messages.Chats(
                chats=_only(self._raw_chats, wanted=(raw.types.Chat, raw.types.ChatEmpty))
            )

        return _only(self._raw_chats, wanted=(raw.types.User, raw.types.UserEmpty))


def answerer(
    peers: dict[int | str, raw.base.InputPeer],
    *,
    raw_chats: list[raw.base.Chat | raw.base.User],
) -> pyrogram.Client:
    # `Answerer` subclasses only the mixin, and the `get_chats` overloads pin
    #  `self: pyrogram.Client`.
    return cast("pyrogram.Client", Answerer(peers, raw_chats=raw_chats))


def _only(
    raw_chats: list[raw.base.Chat | raw.base.User],
    *,
    wanted: type | tuple[type, ...],
) -> list[raw.base.Chat | raw.base.User]:
    return [raw_chat for raw_chat in raw_chats if isinstance(raw_chat, wanted)]


def a_user_peer(user_id: int) -> raw.types.InputPeerUser:
    return raw.types.InputPeerUser(
        user_id=user_id,
        access_hash=0,
    )


def a_channel_peer(channel_id: int) -> raw.types.InputPeerChannel:
    return raw.types.InputPeerChannel(
        channel_id=channel_id,
        access_hash=0,
    )


def a_channel(channel_id: int) -> raw.types.Channel:
    return raw.types.Channel(
        id=channel_id,
        title=f"Channel {channel_id}",
        photo=raw.types.ChatPhotoEmpty(),
        date=0,
        usernames=[],
        restriction_reason=[],
    )


def a_group(group_id: int) -> raw.types.Chat:
    return raw.types.Chat(
        id=group_id,
        title=f"Group {group_id}",
        photo=None,
        participants_count=2,
        date=0,
        version=1,
    )


def a_user(
    user_id: int,
    *,
    is_self: bool | None = None,
) -> raw.types.User:
    # `usernames` and `restriction_reason` are `flags.N?Vector<...>`, and the generated `read()`
    #  gives an absent vector back as `[]`. The parsers iterate both without guarding, so a
    #  hand-built `raw.types.User` has to spell out what the wire implies.
    return raw.types.User(
        id=user_id,
        first_name=f"User {user_id}",
        is_self=is_self,
        usernames=[],
        restriction_reason=[],
    )


@pytest.mark.asyncio
async def test_a_single_username_is_refused_rather_than_read_letter_by_letter() -> None:
    # A `str` is itself an iterable of `str`, so "me" would otherwise be asked for as "m" and "e".
    with pytest.raises(TypeError):
        await answerer({}, raw_chats=[]).get_chats("me")


@pytest.mark.asyncio
async def test_a_list_comes_back_in_the_order_it_was_asked_for() -> None:
    # The three kinds of peer are three separate calls, so the answers arrive grouped by kind
    #  rather than in the order asked. Handing that grouping back would silently reorder a list
    #  the caller is about to zip against its own input.
    peers = {
        7: a_user_peer(7),
        -42: raw.types.InputPeerChat(chat_id=42),
        -1000000000099: a_channel_peer(99),
    }

    chats = await answerer(peers, raw_chats=[a_channel(99), a_user(7), a_group(42)]).get_chats(
        [7, -42, -1000000000099]
    )

    assert [chat.id for chat in chats] == [7, -42, -1000000000099]


@pytest.mark.asyncio
async def test_a_list_leaves_out_a_chat_this_account_can_no_longer_see() -> None:
    # `chatEmpty` is what the server answers for a chat the account has lost access to. A list
    #  holding the `None` it parses to holds a hole nobody can iterate past.
    peers = {
        -42: raw.types.InputPeerChat(chat_id=42),
        -43: raw.types.InputPeerChat(chat_id=43),
    }

    chats = await answerer(peers, raw_chats=[a_group(42), raw.types.ChatEmpty(id=43)]).get_chats(
        [-42, -43]
    )

    assert [chat.id for chat in chats] == [-42]


@pytest.mark.asyncio
async def test_saved_messages_is_matched_through_the_self_flag() -> None:
    # `inputPeerSelf` carries no identifier, so the answer is the only thing that names the
    #  account's own chat. Without reading the `self` flag off it, "me" came back missing.
    peers = {"me": raw.types.InputPeerSelf()}

    chats = await answerer(peers, raw_chats=[a_user(7, is_self=True)]).get_chats(["me"])

    assert [chat.id for chat in chats] == [7]


@pytest.mark.asyncio
async def test_the_own_account_is_found_by_its_id_as_well_as_by_me() -> None:
    # The account's own id resolves to a plain `inputPeerUser`, yet the answer still carries the
    #  `self` flag. Keying that answer under "me" alone lost it for the id, so `get_chat()` with
    #  `force_full=False` raised `PeerIdInvalid` for the account it is running as.
    peers = {"me": raw.types.InputPeerSelf(), 7: a_user_peer(7)}

    chats = await answerer(peers, raw_chats=[a_user(7, is_self=True)]).get_chats(["me", 7])

    assert [chat.id for chat in chats] == [7, 7]


@pytest.mark.asyncio
async def test_saved_messages_is_not_matched_to_another_user_in_the_same_call() -> None:
    # "me" shares its batch with every other peer asked for. Reading the `self` flag off only the
    #  answer that carries it is what keeps "me" from coming back as whichever user or chat the
    #  server happened to answer last.
    peers = {
        "me": raw.types.InputPeerSelf(),
        8: a_user_peer(8),
        -42: raw.types.InputPeerChat(chat_id=42),
    }

    raw_chats = [a_user(7, is_self=True), a_user(8), a_group(42)]

    chats = await answerer(peers, raw_chats=raw_chats).get_chats(["me", 8, -42])

    assert [chat.id for chat in chats] == [7, 8, -42]


@pytest.mark.asyncio
async def test_one_call_is_made_per_kind_of_peer_however_many_identifiers() -> None:
    peers = {
        7: a_user_peer(7),
        8: a_user_peer(8),
        -42: raw.types.InputPeerChat(chat_id=42),
        -43: raw.types.InputPeerChat(chat_id=43),
        -1000000000099: a_channel_peer(99),
    }

    client = Answerer(peers, [])

    await cast("pyrogram.Client", client).get_chats(list(peers))

    assert len(client.queries) == 3


@pytest.mark.parametrize(
    ("peer", "query_type"),
    [
        pytest.param(a_user_peer(7), raw.functions.users.GetUsers, id="user"),
        pytest.param(
            raw.types.InputPeerChat(chat_id=42),
            raw.functions.messages.GetChats,
            id="basic-group",
        ),
        pytest.param(a_channel_peer(99), raw.functions.channels.GetChannels, id="channel"),
    ],
)
@pytest.mark.asyncio
async def test_a_kind_nobody_asked_for_is_not_called(
    peer: raw.base.InputPeer,
    query_type: type[raw.core.TLObject],
) -> None:
    # `get_chat()` with `force_full=False` goes through here with one identifier, and made one
    #  call before it did. Asking the two other kinds with an empty vector would triple that.
    client = Answerer({"chat": peer}, [])

    await cast("pyrogram.Client", client).get_chats(["chat"])

    assert [type(query) for query in client.queries] == [query_type]


@pytest.mark.asyncio
async def test_a_user_known_only_from_a_message_is_asked_for_through_that_message() -> None:
    # `resolve_peer()` falls back to the message cache for a sender this session has no access
    #  hash for, and gives back `inputPeerUserFromMessage`. `users.getUsers` takes an `InputUser`,
    #  so the peer has to become `inputUserFromMessage`; left unrouted, no call was made and
    #  `get_chat()` with `force_full=False` raised `PeerIdInvalid` for a peer it had resolved.
    group = raw.types.InputPeerChat(chat_id=42)
    peers = {
        7: raw.types.InputPeerUserFromMessage(
            peer=group,
            msg_id=5,
            user_id=7,
        ),
    }

    client = Answerer(peers, [a_user(7)])

    chats = await cast("pyrogram.Client", client).get_chats([7])

    assert [chat.id for chat in chats] == [7]
    # `TLObject.__eq__` compares attributes, not constructors, and the from-message `InputPeer`
    #  carries the very attributes its `InputUser` / `InputChannel` twin does; the bytes do differ.
    assert [query.write() for query in client.queries] == [
        raw.functions.users.GetUsers(
            id=[
                raw.types.InputUserFromMessage(
                    peer=group,
                    msg_id=5,
                    user_id=7,
                ),
            ],
        ).write(),
    ]


@pytest.mark.asyncio
async def test_a_channel_known_only_from_a_message_is_asked_for_through_that_message() -> None:
    # The same fallback gives a channel that posted in a group back as
    #  `inputPeerChannelFromMessage`, and `channels.getChannels` takes an `InputChannel`.
    group = raw.types.InputPeerChat(chat_id=42)
    peers = {
        -1000000000099: raw.types.InputPeerChannelFromMessage(
            peer=group,
            msg_id=5,
            channel_id=99,
        ),
    }

    client = Answerer(peers, [a_channel(99)])

    chats = await cast("pyrogram.Client", client).get_chats([-1000000000099])

    assert [chat.id for chat in chats] == [-1000000000099]
    assert [query.write() for query in client.queries] == [
        raw.functions.channels.GetChannels(
            id=[
                raw.types.InputChannelFromMessage(
                    peer=group,
                    msg_id=5,
                    channel_id=99,
                ),
            ],
        ).write(),
    ]
