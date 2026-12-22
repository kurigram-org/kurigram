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

import pyrogram
from pyrogram import raw, types
from tests.unit.raw_chats import raw_channel, raw_group


@pytest.fixture
def client() -> pyrogram.Client:
    return pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )


@pytest.mark.asyncio
async def test_a_chat_rule_lists_the_chats_it_names_and_can_see(client: pyrogram.Client) -> None:
    # A rule names its chats by bare id. An id missing from `chats` and a `chatEmpty` are chats
    #  this account can no longer see, and are left out.
    rule = raw.types.PrivacyValueAllowChatParticipants(chats=[40, 41, 42, 99])
    chats = {41: raw.types.ChatEmpty(id=41), 42: raw_group(42), 99: raw_channel(99)}

    privacy_rule = await types.PrivacyRule._parse(client, rule, {}, chats)

    assert privacy_rule.chats is not None
    assert [chat.id for chat in privacy_rule.chats] == [-42, -1000000000099]
