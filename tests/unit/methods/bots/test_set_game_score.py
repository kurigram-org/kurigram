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

from typing import TYPE_CHECKING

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


async def test_inline_score_goes_to_the_inline_message_dc(
    session_probe_factory: SessionProbeFactory,
) -> None:
    probe = await session_probe_factory(True)

    result = await probe.client.set_game_score(
        user_id=7,
        score=1000,
        inline_message_id=INLINE_MESSAGE_ID,
    )

    assert result is True
    assert probe.requested_sessions == [(INLINE_MESSAGE_DC_ID, True)]
    assert probe.session.sent == [
        SentQuery(
            query=raw.functions.messages.SetInlineGameScore(
                id=RAW_INLINE_MESSAGE_ID,
                user_id=raw.types.InputUser(
                    user_id=7,
                    access_hash=0,
                ),
                score=1000,
                edit_message=True,
            ).write(),
            settings=CLIENT_SETTINGS,
        )
    ]


async def test_inline_forced_score_without_message_edit(
    session_probe_factory: SessionProbeFactory,
) -> None:
    probe = await session_probe_factory(True)

    await probe.client.set_game_score(
        user_id=7,
        score=25,
        force=True,
        disable_edit_message=True,
        inline_message_id=INLINE_MESSAGE_ID,
    )

    assert probe.session.sent == [
        SentQuery(
            query=raw.functions.messages.SetInlineGameScore(
                id=RAW_INLINE_MESSAGE_ID,
                user_id=raw.types.InputUser(
                    user_id=7,
                    access_hash=0,
                ),
                score=25,
                force=True,
                edit_message=False,
            ).write(),
            settings=CLIENT_SETTINGS,
        )
    ]
