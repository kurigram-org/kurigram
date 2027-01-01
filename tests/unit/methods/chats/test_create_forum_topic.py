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

from pyrogram import raw, types
from pyrogram.methods.chats.create_forum_topic import CreateForumTopic

_CHANNEL_ID: Final = 42
_TOPIC_ID: Final = 251


class FakeClient(CreateForumTopic):
    """A client returning a caller-supplied `Updates` payload from `messages.CreateForumTopic`."""

    def __init__(self, response: raw.base.Updates) -> None:
        self._response = response

    def rnd_id(self) -> int:
        return 123456

    async def resolve_peer(self, peer_id: int | str) -> raw.types.InputPeerChannel:
        return raw.types.InputPeerChannel(channel_id=_CHANNEL_ID, access_hash=0)

    async def invoke(self, query: raw.functions.messages.CreateForumTopic) -> raw.base.Updates:
        return self._response


def _topic_create_message(
    *,
    msg_id: int = _TOPIC_ID,
    from_id: raw.base.Peer | None = None,
    icon_emoji_id: int | None = None,
    reply_to: raw.base.MessageReplyHeader | None = None,
) -> raw.types.MessageService:
    return raw.types.MessageService(
        id=msg_id,
        peer_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        from_id=from_id,
        reply_to=reply_to,
        date=1700000000,
        action=raw.types.MessageActionTopicCreate(
            title="Announcements",
            icon_color=0x6FB9F0,
            icon_emoji_id=icon_emoji_id,
        ),
    )


@pytest.mark.asyncio
async def test_create_forum_topic_finds_topic_update_at_any_index() -> None:
    # The server does not guarantee `UpdateNewChannelMessage` sits at `r.updates[1]`.
    response = raw.types.Updates(
        updates=[
            raw.types.UpdateNewChannelMessage(
                message=_topic_create_message(
                    from_id=raw.types.PeerUser(user_id=7),
                    icon_emoji_id=5368324170671202286,
                ),
                pts=10,
                pts_count=1,
            ),
            raw.types.UpdateReadChannelInbox(
                channel_id=_CHANNEL_ID,
                max_id=_TOPIC_ID,
                still_unread_count=0,
                pts=10,
            ),
        ],
        users=[raw.types.User(id=7, first_name="Alice")],
        chats=[],
        date=1700000000,
        seq=0,
    )

    topic = await FakeClient(response).create_forum_topic(-1000000000042, "Announcements")

    assert topic.id == _TOPIC_ID
    assert topic.name == "Announcements"
    assert topic.icon_custom_emoji_id == "5368324170671202286"
    assert topic.creator is not None
    assert topic.creator.id == 7


@pytest.mark.asyncio
async def test_create_forum_topic_handles_anonymous_creator_and_no_custom_emoji() -> None:
    # Anonymous supergroup admins produce a `MessageService` with `from_id=None`,
    # and topics without a custom icon have `icon_emoji_id=None`.
    response = raw.types.Updates(
        updates=[
            raw.types.UpdateMessageID(id=_TOPIC_ID, random_id=123456),
            raw.types.UpdateReadChannelInbox(
                channel_id=_CHANNEL_ID,
                max_id=_TOPIC_ID,
                still_unread_count=0,
                pts=11,
            ),
            raw.types.UpdateNewChannelMessage(
                message=_topic_create_message(
                    from_id=None,
                    icon_emoji_id=None,
                    reply_to=raw.types.MessageReplyHeader(
                        reply_to_msg_id=1,
                        reply_to_top_id=None,
                    ),
                ),
                pts=11,
                pts_count=1,
            ),
        ],
        users=[],
        chats=[],
        date=1700000000,
        seq=0,
    )

    topic = await FakeClient(response).create_forum_topic(-1000000000042, "Announcements")

    assert topic.id == _TOPIC_ID
    assert topic.creator is None
    assert topic.icon_custom_emoji_id is None


@pytest.mark.asyncio
async def test_create_forum_topic_raises_when_topic_message_missing() -> None:
    response = raw.types.Updates(
        updates=[raw.types.UpdateMessageID(id=_TOPIC_ID, random_id=123456)],
        users=[],
        chats=[],
        date=1700000000,
        seq=0,
    )

    with pytest.raises(ValueError, match="without a topic creation message"):
        await FakeClient(response).create_forum_topic(-1000000000042, "Announcements")


@pytest.mark.asyncio
async def test_forum_topic_parse_keeps_none_for_missing_icon_emoji_id() -> None:
    raw_topic = raw.types.ForumTopic(
        id=_TOPIC_ID,
        date=1700000000,
        peer=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        title="General",
        icon_color=0x6FB9F0,
        icon_emoji_id=None,
        top_message=_TOPIC_ID,
        read_inbox_max_id=_TOPIC_ID,
        read_outbox_max_id=_TOPIC_ID,
        unread_count=0,
        unread_mentions_count=0,
        unread_reactions_count=0,
        unread_poll_votes_count=0,
        from_id=raw.types.PeerUser(user_id=7),
        notify_settings=raw.types.PeerNotifySettings(),
    )

    parsed = await types.ForumTopic._parse(None, raw_topic)

    assert parsed is not None
    assert parsed.id == _TOPIC_ID
    assert parsed.icon_custom_emoji_id is None
