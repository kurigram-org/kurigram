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

from pyrogram import raw, types
from ..conftest import (
    CLIENT_SETTINGS,
    INLINE_MESSAGE_DC_ID,
    INLINE_MESSAGE_ID,
    RAW_INLINE_MESSAGE_ID,
    SentQuery,
)

if TYPE_CHECKING:
    from ..conftest import SessionProbeFactory


async def test_edit_goes_to_the_inline_message_dc_with_the_client_settings(
    session_probe_factory: SessionProbeFactory,
) -> None:
    probe = await session_probe_factory(True)

    reply_markup = types.InlineKeyboardMarkup(
        [[types.InlineKeyboardButton("Play", callback_data="play")]],
    )

    result = await probe.client.edit_inline_reply_markup(INLINE_MESSAGE_ID, reply_markup)

    # The markup's own serialization is not under test here, only where and how the edit is sent.

    assert result is True
    assert probe.requested_sessions == [(INLINE_MESSAGE_DC_ID, True)]
    assert probe.session.sent == [
        SentQuery(
            query=raw.functions.messages.EditInlineBotMessage(
                id=RAW_INLINE_MESSAGE_ID,
                reply_markup=await reply_markup.write(probe.client),
            ).write(),
            settings=CLIENT_SETTINGS,
        )
    ]
