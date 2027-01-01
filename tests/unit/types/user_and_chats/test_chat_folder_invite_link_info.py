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
async def test_a_new_folder_lists_its_chats_as_missing(client: pyrogram.Client) -> None:
    invite = raw.types.chatlists.ChatlistInvite(
        title=raw.types.TextWithEntities(
            text="Folder",
            entities=[],
        ),
        peers=[],
        chats=[raw.types.ChatEmpty(id=41), raw_channel(99)],
        users=[],
    )

    info = await types.ChatFolderInviteLinkInfo._parse(client, invite)

    assert info.missing_chats is not None
    assert [chat.id for chat in info.missing_chats] == [-1000000000099]


@pytest.mark.asyncio
async def test_a_folder_already_added_splits_its_chats_into_missing_and_added(
    client: pyrogram.Client,
) -> None:
    # `missing_peers` and `already_peers` name different chats out of the shared `chats`, and
    #  a chat this account can no longer see comes back as `chatEmpty` and is left out.
    invite = raw.types.chatlists.ChatlistInviteAlready(
        filter_id=2,
        missing_peers=[
            raw.types.PeerChat(chat_id=41),
            raw.types.PeerChat(chat_id=42),
        ],
        already_peers=[raw.types.PeerChannel(channel_id=99)],
        chats=[raw.types.ChatEmpty(id=41), raw_group(42), raw_channel(99)],
        users=[],
    )

    info = await types.ChatFolderInviteLinkInfo._parse(client, invite)

    assert info.missing_chats is not None
    assert info.added_chats is not None
    assert [chat.id for chat in info.missing_chats] == [-42]
    assert [chat.id for chat in info.added_chats] == [-1000000000099]
