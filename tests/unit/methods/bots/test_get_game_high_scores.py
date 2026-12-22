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

from typing import TYPE_CHECKING, Final

import pytest

from pyrogram import raw
from ..conftest import (
    CLIENT_SETTINGS,
    INLINE_MESSAGE_DC_ID,
    INLINE_MESSAGE_ID,
    RAW_INLINE_MESSAGE_ID,
    SentQuery,
)

if TYPE_CHECKING:
    from ..conftest import SessionProbeFactory

_HIGH_SCORES: Final[raw.types.messages.HighScores] = raw.types.messages.HighScores(
    scores=[
        raw.types.HighScore(
            pos=1,
            user_id=7,
            score=1000,
        )
    ],
    users=[
        raw.types.User(
            id=7,
            access_hash=99,
        )
    ],
)


async def test_inline_high_scores_come_from_the_inline_message_dc(
    session_probe_factory: SessionProbeFactory,
) -> None:
    probe = await session_probe_factory(_HIGH_SCORES)

    result = await probe.client.get_game_high_scores(7, inline_message_id=INLINE_MESSAGE_ID)

    assert [(score.user.id, score.score, score.position) for score in result] == [(7, 1000, 1)]
    assert probe.requested_sessions == [(INLINE_MESSAGE_DC_ID, True)]
    assert probe.session.sent == [
        SentQuery(
            query=raw.functions.messages.GetInlineGameHighScores(
                id=RAW_INLINE_MESSAGE_ID,
                user_id=raw.types.InputUser(
                    user_id=7,
                    access_hash=0,
                ),
            ).write(),
            settings=CLIENT_SETTINGS,
        )
    ]


@pytest.mark.parametrize(
    "message_ids",
    [
        pytest.param({"inline_message_id": INLINE_MESSAGE_ID}, id="inline"),
        pytest.param({"chat_id": 100, "message_id": 5}, id="chat"),
    ],
)
async def test_a_user_from_the_score_table_resolves_afterwards(
    session_probe_factory: SessionProbeFactory,
    message_ids: dict[str, int | str],
) -> None:
    probe = await session_probe_factory(_HIGH_SCORES)

    await probe.client.get_game_high_scores(7, **message_ids)

    assert await probe.client.storage.get_peer_by_id(7) == raw.types.InputPeerUser(
        user_id=7,
        access_hash=99,
    )


async def test_chat_high_scores_keep_the_positional_call(
    session_probe_factory: SessionProbeFactory,
) -> None:
    probe = await session_probe_factory(_HIGH_SCORES)

    result = await probe.client.get_game_high_scores(7, 100, 5)

    assert [(score.user.id, score.score, score.position) for score in result] == [(7, 1000, 1)]
    assert probe.requested_sessions == []
    assert probe.session.sent == [
        SentQuery(
            query=raw.functions.messages.GetGameHighScores(
                peer=raw.types.InputUser(
                    user_id=100,
                    access_hash=0,
                ),
                id=5,
                user_id=raw.types.InputUser(
                    user_id=7,
                    access_hash=0,
                ),
            ).write(),
            settings=CLIENT_SETTINGS,
        )
    ]


@pytest.mark.parametrize(
    "message_ids",
    [
        pytest.param({}, id="neither"),
        pytest.param({"chat_id": 100}, id="chat_id_only"),
        pytest.param({"message_id": 5}, id="message_id_only"),
    ],
)
async def test_without_a_full_message_id_raises(
    session_probe_factory: SessionProbeFactory,
    message_ids: dict[str, int],
) -> None:
    probe = await session_probe_factory(_HIGH_SCORES)

    with pytest.raises(ValueError, match="chat_id and message_id are required"):
        await probe.client.get_game_high_scores(7, **message_ids)

    assert probe.session.sent == []
