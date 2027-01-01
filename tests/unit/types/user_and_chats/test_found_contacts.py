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
from tests.unit.raw_chats import raw_channel, raw_group, raw_user


@pytest.fixture
def client() -> pyrogram.Client:
    return pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )


@pytest.mark.asyncio
async def test_each_result_list_is_built_from_its_own_peers(client: pyrogram.Client) -> None:
    # `my_results` and `results` name different peers out of the shared `users` and `chats`, and
    #  a chat this account can no longer see comes back as `chatEmpty` and is left out.
    found = raw.types.contacts.Found(
        my_results=[
            raw.types.PeerUser(user_id=7),
            raw.types.PeerChat(chat_id=41),
            raw.types.PeerChannel(channel_id=99),
        ],
        results=[raw.types.PeerChat(chat_id=42)],
        chats=[raw.types.ChatEmpty(id=41), raw_group(42), raw_channel(99)],
        users=[raw_user(7)],
    )

    contacts = await types.FoundContacts._parse(client, found)

    assert contacts.my_results is not None
    assert contacts.global_results is not None
    assert [chat.id for chat in contacts.my_results] == [7, -1000000000099]
    assert [chat.id for chat in contacts.global_results] == [-42]


@pytest.mark.asyncio
async def test_a_list_holding_only_empty_chats_is_none(client: pyrogram.Client) -> None:
    found = raw.types.contacts.Found(
        my_results=[raw.types.PeerChat(chat_id=41)],
        results=[],
        chats=[raw.types.ChatEmpty(id=41)],
        users=[],
    )

    contacts = await types.FoundContacts._parse(client, found)

    assert (contacts.my_results, contacts.global_results) == (None, None)
