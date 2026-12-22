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

from typing import Final

import pytest

import pyrogram
from pyrogram import raw, utils

_GROUP_ID: Final[int] = 7
_BOT_ID: Final[int] = 9
_SOURCE_ID: Final[int] = 8


@pytest.mark.parametrize(
    ("listed_bot", "expected"),
    [
        pytest.param(raw.types.UserEmpty(id=_BOT_ID), None, id="user-empty"),
        pytest.param(
            raw.types.User(
                id=_BOT_ID,
                first_name="Bot",
                access_hash=0,
            ),
            "Bot",
            id="user",
        ),
    ],
)
@pytest.mark.asyncio
async def test_a_via_bot_answered_as_user_empty_is_left_out(
    listed_bot: raw.base.User,
    *,
    expected: str | None,
) -> None:
    # `User._parse` raises `EmptyObjectError` on `userEmpty`, so a method answer listing
    #  one must leave it out rather than fail the whole call.
    client = pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )

    answer = raw.types.messages.Messages(
        messages=[
            raw.types.Message(
                id=1,
                peer_id=raw.types.PeerChat(chat_id=_GROUP_ID),
                date=1,
                message="",
                via_bot_id=_BOT_ID,
            ),
        ],
        topics=[],
        chats=[
            raw.types.Chat(
                id=_GROUP_ID,
                title="Group",
                photo=raw.types.ChatPhotoEmpty(),
                participants_count=2,
                date=1,
                version=1,
            ),
        ],
        users=[listed_bot],
    )

    [message] = await utils.parse_messages(client, answer, replies=0)

    assert (message.via_bot.first_name if message.via_bot else None) == expected


@pytest.mark.parametrize(
    ("listed_chat", "expected_id"),
    [
        pytest.param(raw.types.ChatEmpty(id=_SOURCE_ID), None, id="chat-empty"),
        pytest.param(
            raw.types.Channel(
                id=_SOURCE_ID,
                title="Source",
                photo=raw.types.ChatPhotoEmpty(),
                date=1,
                access_hash=0,
            ),
            -1000000000000 - _SOURCE_ID,
            id="channel",
        ),
    ],
)
async def test_a_source_chat_answered_as_chat_empty_is_left_out(
    listed_chat: raw.base.Chat,
    *,
    expected_id: int | None,
) -> None:
    # A forward source or a sender chat listed as `chatEmpty` reached the chat parsers, which
    #  read fields only a full chat carries, and failed the whole call.
    client = pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )

    source = raw.types.PeerChannel(channel_id=_SOURCE_ID)
    answer = raw.types.messages.Messages(
        messages=[
            raw.types.Message(
                id=1,
                peer_id=raw.types.PeerChat(chat_id=_GROUP_ID),
                date=1,
                message="",
                fwd_from=raw.types.MessageFwdHeader(
                    date=1,
                    from_id=source,
                ),
            ),
            raw.types.Message(
                id=2,
                peer_id=raw.types.PeerChat(chat_id=_GROUP_ID),
                date=1,
                message="",
                from_id=source,
            ),
        ],
        topics=[],
        chats=[
            raw.types.Chat(
                id=_GROUP_ID,
                title="Group",
                photo=raw.types.ChatPhotoEmpty(),
                participants_count=2,
                date=1,
                version=1,
            ),
            listed_chat,
        ],
        users=[],
    )

    forwarded, sent = await utils.parse_messages(client, answer, replies=0)

    sender_chats = [forwarded.forward_origin.sender_chat, sent.sender_chat]

    assert [chat.id if chat else None for chat in sender_chats] == [expected_id, expected_id]
