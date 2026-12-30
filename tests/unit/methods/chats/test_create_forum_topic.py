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

from pyrogram import raw, types
from pyrogram.methods.chats.create_forum_topic import CreateForumTopic


class FakeClient(CreateForumTopic):
    def __init__(self, response: raw.types.Updates) -> None:
        self._response = response

    def rnd_id(self) -> int:
        return 1

    async def resolve_peer(self, peer_id: int | str) -> raw.base.InputPeer:
        return raw.types.InputPeerUser(user_id=int(peer_id), access_hash=0)

    async def invoke(self, query: raw.functions.messages.CreateForumTopic) -> raw.types.Updates:
        return self._response


@pytest.mark.asyncio
async def test_create_forum_topic_finds_topic_create_message_at_any_index() -> None:
    service_message = raw.types.MessageService(
        id=29,
        peer_id=raw.types.PeerUser(user_id=5518687442),
        date=1700000000,
        action=raw.types.MessageActionTopicCreate(
            title="Test Topic",
            icon_color=0x6FB9F0,
            icon_emoji_id=None,
        ),
        from_id=None,
    )

    response = raw.types.Updates(
        updates=[
            raw.types.UpdateNewMessage(message=service_message, pts=1, pts_count=1),
        ],
        users=[],
        chats=[],
        date=1700000000,
        seq=0,
    )

    client = FakeClient(response)
    topic = await client.create_forum_topic(chat_id=5518687442, name="Test Topic")

    assert topic.id == 29
    assert topic.name == "Test Topic"
    assert topic.icon_color == 0x6FB9F0
    assert topic.icon_custom_emoji_id is None
    assert topic.creator is None


@pytest.mark.asyncio
async def test_forum_topic_parse_handles_missing_emoji_id() -> None:
    raw_topic = raw.types.ForumTopic(
        id=29,
        date=1700000000,
        peer=raw.types.PeerUser(user_id=5518687442),
        title="Test Topic",
        icon_color=0x6FB9F0,
        icon_emoji_id=None,
        top_message=30,
        read_inbox_max_id=0,
        read_outbox_max_id=0,
        unread_count=0,
        unread_mentions_count=0,
        unread_reactions_count=0,
        unread_poll_votes_count=0,
        from_id=raw.types.PeerUser(user_id=5518687442),
        notify_settings=raw.types.PeerNotifySettings(),
    )

    topic = await types.ForumTopic._parse(None, raw_topic)

    assert topic is not None
    assert topic.id == 29
    assert topic.icon_custom_emoji_id is None
    assert topic.creator is None
