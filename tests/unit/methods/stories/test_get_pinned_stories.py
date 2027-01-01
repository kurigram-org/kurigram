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
"""`get_pinned_stories` fetches a channel only when the answer leaves it out."""

from __future__ import annotations as _annotations

from typing import TYPE_CHECKING, Final

import pytest

from pyrogram import raw
from pyrogram.methods.stories.get_pinned_stories import GetPinnedStories

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyrogram.raw.core import TLObject

_CHANNEL: Final[raw.types.Channel] = raw.types.Channel(
    id=7654321,
    title="channel",
    photo=raw.types.ChatPhotoEmpty(),
    date=0,
    access_hash=1,
)


class _FakeClient(GetPinnedStories):
    """Answers every request with one story, recording what was sent."""

    fetch_stories: bool = False
    me: None = None

    def __init__(self, *, answered_chats: list[raw.base.Chat]) -> None:
        self._answered_chats = answered_chats
        self._sent: list[str] = []

    @property
    def sent(self) -> Sequence[str]:
        return self._sent

    async def resolve_peer(self, peer_id: int | str) -> raw.base.InputPeer:
        return raw.types.InputPeerChannel(
            channel_id=_CHANNEL.id,
            access_hash=1,
        )

    async def invoke(self, query: TLObject) -> TLObject:
        self._sent.append(type(query).__name__)

        if isinstance(query, raw.functions.channels.GetChannels):
            return raw.types.messages.Chats(chats=[_CHANNEL])

        story = raw.types.StoryItem(
            id=1,
            date=0,
            expire_date=0,
            media=raw.types.MessageMediaEmpty(),
        )

        return raw.types.stories.Stories(
            count=1,
            stories=[story],
            chats=self._answered_chats,
            users=[],
        )


@pytest.mark.parametrize(
    ("answered_chats", "expected"),
    [
        pytest.param([_CHANNEL], ["GetPinnedStories"], id="channel-in-the-answer"),
        pytest.param([], ["GetPinnedStories", "GetChannels"], id="channel-missing"),
    ],
)
async def test_the_channel_is_fetched_only_when_the_answer_leaves_it_out(
    *,
    answered_chats: list[raw.base.Chat],
    expected: list[str],
) -> None:
    client = _FakeClient(answered_chats=answered_chats)

    pinned = client.get_pinned_stories(
        chat_id="channel",
        limit=1,
    )

    stories = [story async for story in pinned]

    assert len(stories) == 1
    assert client.sent == expected
