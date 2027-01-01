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

import pyrogram
from pyrogram import raw, types


async def test_a_guard_bot_answer_carries_its_join_query() -> None:
    # Layer 228 replaced the answer's `webview` with a bare `query_id`, and reading the
    #  old field raised `AttributeError` for every chat guarded by a bot.
    result = raw.types.messages.ChatInviteJoinResultWebView(
        bot_id=5,
        query_id=42,
        users=[
            raw.types.User(
                id=5,
                first_name="Guard",
                access_hash=0,
                bot=True,
            ),
        ],
    )

    client = pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )

    parsed = await types.ChatJoinResult._parse(client, result)

    assert isinstance(parsed, types.ChatJoinResultGuardBotApprovalRequired)
    assert (parsed.bot.id, parsed.query_id) == (5, "42")
