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
from pathlib import Path
from typing import TYPE_CHECKING, Final

import pytest

from pyrogram import raw
from pyrogram.utils.peers import (
    PEERS_WITH_A_CHANNEL_ID,
    PEERS_WITH_A_CHAT_ID,
    PEERS_WITH_A_USER_ID,
    get_peer_id,
    get_peer_type,
    get_raw_peer_id,
)

if TYPE_CHECKING:
    from pyrogram.raw.core import TLObject

_SCHEMA: Final[Path] = (
    Path(__file__).resolve().parents[3] / "compiler" / "api" / "source" / "main_api.tl"
)

_PEER_CONSTRUCTOR: Final[re.Pattern[str]] = re.compile(
    r"^(?P<name>\w+)#[0-9a-f]+ (?P<fields>.*)= (?:Peer|InputPeer|RequestedPeer);$",
    re.MULTILINE,
)

_EMPTY_INPUT_PEER: Final = raw.types.InputPeerEmpty()


@pytest.mark.parametrize(
    ("peer", "expected"),
    [
        pytest.param(raw.types.PeerUser(user_id=10), 10, id="peer-user"),
        pytest.param(
            raw.types.InputPeerUser(
                user_id=10,
                access_hash=0,
            ),
            10,
            id="input-peer-user",
        ),
        pytest.param(
            raw.types.InputPeerUserFromMessage(
                peer=_EMPTY_INPUT_PEER,
                msg_id=1,
                user_id=10,
            ),
            10,
            id="input-peer-user-from-message",
        ),
        pytest.param(raw.types.RequestedPeerUser(user_id=10), 10, id="requested-peer-user"),
        pytest.param(raw.types.PeerChat(chat_id=20), 20, id="peer-chat"),
        pytest.param(raw.types.InputPeerChat(chat_id=20), 20, id="input-peer-chat"),
        pytest.param(raw.types.RequestedPeerChat(chat_id=20), 20, id="requested-peer-chat"),
        pytest.param(raw.types.PeerChannel(channel_id=30), 30, id="peer-channel"),
        pytest.param(
            raw.types.InputPeerChannel(
                channel_id=30,
                access_hash=0,
            ),
            30,
            id="input-peer-channel",
        ),
        pytest.param(
            raw.types.InputPeerChannelFromMessage(
                peer=_EMPTY_INPUT_PEER,
                msg_id=1,
                channel_id=30,
            ),
            30,
            id="input-peer-channel-from-message",
        ),
        pytest.param(
            raw.types.RequestedPeerChannel(channel_id=30),
            30,
            id="requested-peer-channel",
        ),
        pytest.param(raw.types.InputPeerSelf(), None, id="input-peer-self"),
        pytest.param(10, 10, id="user-id"),
        pytest.param(-20, 20, id="chat-id"),
        pytest.param(-1000000000030, 30, id="channel-id"),
        pytest.param(-3000000000000, 2000000000000, id="monoforum-id"),
        pytest.param(-2002147483649, 1002147483649, id="monoforum-id-min"),
        pytest.param(-4000000000000, 3000000000000, id="monoforum-id-max"),
        pytest.param(-1997852516352, 997852516352, id="channel-id-max"),
        # The zero markers and the ranges between the valid ones carry no raw id,
        #  and neither does a secret chat: returning a number for them invents a
        #  channel id in the reserved gap.
        pytest.param(-1000000000000, None, id="zero-channel-id"),
        pytest.param(-1997852516353, None, id="channel-id-above-max"),
        pytest.param(-2000000000000, None, id="zero-secret-chat-id"),
        pytest.param(-2000000000001, None, id="secret-chat-id"),
        pytest.param(-2002147483648, None, id="secret-chat-id-max"),
        pytest.param(-4000000000001, None, id="monoforum-id-above-max"),
        pytest.param(0, None, id="zero"),
        pytest.param(None, None, id="none"),
    ],
)
def test_get_raw_peer_id(
    peer: int | raw.base.Peer | raw.base.InputPeer | raw.base.RequestedPeer | None,
    *,
    expected: int | None,
) -> None:
    assert get_raw_peer_id(peer) == expected


@pytest.mark.parametrize(
    ("peer", "expected"),
    [
        pytest.param(raw.types.PeerUser(user_id=10), 10, id="user"),
        pytest.param(raw.types.PeerChat(chat_id=20), -20, id="chat"),
        pytest.param(raw.types.PeerChannel(channel_id=30), -1000000000030, id="channel"),
    ],
)
def test_get_peer_id(
    peer: raw.base.Peer,
    *,
    expected: int,
) -> None:
    assert get_peer_id(peer) == expected


def test_get_peer_id_rejects_a_peer_without_an_id() -> None:
    with pytest.raises(ValueError, match="Peer type invalid"):
        get_peer_id(raw.types.InputPeerSelf())


# A constructor a new layer adds with an id field would otherwise fall through both
#  functions: `get_raw_peer_id` returns `None`, `get_peer_id` raises.
@pytest.mark.parametrize(
    ("attribute", "peers"),
    [
        pytest.param("user_id", PEERS_WITH_A_USER_ID, id="user"),
        pytest.param("chat_id", PEERS_WITH_A_CHAT_ID, id="chat"),
        pytest.param("channel_id", PEERS_WITH_A_CHANNEL_ID, id="channel"),
    ],
)
def test_peer_tuples_match_the_schema(
    attribute: str,
    *,
    peers: tuple[type[TLObject], ...],
) -> None:
    schema = _SCHEMA.read_text()
    expected_constructors = {
        match["name"][0].upper() + match["name"][1:]
        for match in _PEER_CONSTRUCTOR.finditer(schema)
        if f" {attribute}:" in f" {match['fields']}"
    }

    assert {peer.__name__ for peer in peers} == expected_constructors


@pytest.mark.parametrize(
    ("peer_id", "expected"),
    [
        pytest.param(10, "user", id="user"),
        pytest.param(-20, "chat", id="chat"),
        pytest.param(-1000000000030, "channel", id="channel"),
        pytest.param(-1997852516352, "channel", id="channel-max"),
        pytest.param(-2000000000001, "secret_chat", id="secret-chat"),
        pytest.param(-2002147483648, "secret_chat", id="secret-chat-max"),
        pytest.param(-2002147483649, "monoforum", id="monoforum-min"),
        pytest.param(-3000000000000, "monoforum", id="monoforum"),
        pytest.param(-4000000000000, "monoforum", id="monoforum-max"),
    ],
)
def test_get_peer_type(peer_id: int, *, expected: str) -> None:
    assert get_peer_type(peer_id) == expected


@pytest.mark.parametrize(
    "peer_id",
    [
        pytest.param(0, id="zero"),
        pytest.param(-1000000000000, id="zero-channel-id"),
        pytest.param(-1997852516353, id="channel-id-above-max"),
        pytest.param(-2000000000000, id="zero-secret-chat-id"),
        pytest.param(-4000000000001, id="monoforum-id-above-max"),
    ],
)
def test_get_peer_type_rejects_ids_outside_every_range(peer_id: int) -> None:
    with pytest.raises(ValueError, match="Peer id invalid"):
        get_peer_type(peer_id)
