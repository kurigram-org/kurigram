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

import pytest

from pyrogram import enums, raw, types


def _media_poll(recent_voters: list[raw.base.Peer]) -> raw.types.MessageMediaPoll:
    return raw.types.MessageMediaPoll(
        poll=raw.types.Poll(
            id=1,
            question=raw.types.TextWithEntities(
                text="Question",
                entities=[],
            ),
            answers=[
                raw.types.PollAnswer(
                    text=raw.types.TextWithEntities(
                        text="Answer",
                        entities=[],
                    ),
                    option=b"0",
                )
            ],
            hash=0,
            public_voters=True,
        ),
        results=raw.types.PollResults(
            results=[
                raw.types.PollAnswerVoters(
                    option=b"0",
                    voters=len(recent_voters),
                    recent_voters=recent_voters,
                )
            ],
            total_voters=len(recent_voters),
        ),
    )


def _user(user_id: int) -> raw.types.User:
    return raw.types.User(
        id=user_id,
        first_name="Voter",
        usernames=[],
        restriction_reason=[],
    )


def _channel(channel_id: int) -> raw.types.Channel:
    return raw.types.Channel(
        id=channel_id,
        title="Channel",
        photo=raw.types.ChatPhotoEmpty(),
        date=0,
        broadcast=True,
        usernames=[],
        restriction_reason=[],
    )


@pytest.mark.parametrize(
    ("recent_voters", "users", "chats", "expected_voters"),
    [
        # The channel voter used to be looked up in `users` only and came back as `None`.
        pytest.param(
            [raw.types.PeerUser(user_id=10), raw.types.PeerChannel(channel_id=20)],
            {10: _user(10)},
            {20: _channel(20)},
            [(10, enums.ChatType.PRIVATE), (-1000000000020, enums.ChatType.CHANNEL)],
            id="user-and-channel",
        ),
        # User and channel ids overlap, so a lookup by the raw id alone returned the user here.
        #  https://core.telegram.org/api/peers#peer-id
        pytest.param(
            [raw.types.PeerChannel(channel_id=20)],
            {20: _user(20)},
            {20: _channel(20)},
            [(-1000000000020, enums.ChatType.CHANNEL)],
            id="channel-sharing-a-user-id",
        ),
        pytest.param(
            [raw.types.PeerUser(user_id=20)],
            {20: _user(20)},
            {20: _channel(20)},
            [(20, enums.ChatType.PRIVATE)],
            id="user-sharing-a-channel-id",
        ),
    ],
)
async def test_a_recent_voter_parses_by_its_peer_type(
    *,
    recent_voters: list[raw.base.Peer],
    users: dict[int, raw.base.User],
    chats: dict[int, raw.base.Chat],
    expected_voters: list[tuple[int, enums.ChatType]],
) -> None:
    poll = await types.Poll._parse(
        None,
        _media_poll(recent_voters),
        users=users,
        chats=chats,
    )

    parsed_voters = poll.options[0].recent_voters

    assert parsed_voters is not None
    assert [(voter.id, voter.type) for voter in parsed_voters] == expected_voters


async def test_an_unknown_recent_voter_parses_as_none() -> None:
    poll = await types.Poll._parse(
        None,
        _media_poll([raw.types.PeerChannel(channel_id=20)]),
        users={},
        chats={},
    )

    assert poll.options[0].recent_voters == [None]
