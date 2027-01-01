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

from pyrogram import Client, raw

_TOPIC_CREATED: Final[raw.types.MessageService] = raw.types.MessageService(
    id=1,
    peer_id=raw.types.PeerChannel(channel_id=1),
    date=1,
    action=raw.types.MessageActionTopicCreate(
        title="Topic",
        icon_color=0,
    ),
)


def _client_answering_with(
    message: raw.base.Message,
    *,
    monkeypatch: pytest.MonkeyPatch,
) -> Client:
    client = Client(
        name="create_forum_topic",
        in_memory=True,
    )

    async def invoke(query: raw.functions.messages.CreateForumTopic) -> raw.types.Updates:
        return raw.types.Updates(
            updates=[
                raw.types.UpdateMessageID(
                    id=1,
                    random_id=0,
                ),
                raw.types.UpdateNewChannelMessage(
                    message=message,
                    pts=1,
                    pts_count=1,
                ),
            ],
            users=[],
            chats=[],
            date=1,
            seq=1,
        )

    async def resolve_peer(peer_id: int | str) -> raw.types.InputPeerChannel:
        return raw.types.InputPeerChannel(
            channel_id=1,
            access_hash=0,
        )

    monkeypatch.setattr(client, "invoke", invoke)
    monkeypatch.setattr(client, "resolve_peer", resolve_peer)
    return client


async def test_a_topic_creation_message_gives_the_topic(monkeypatch: pytest.MonkeyPatch) -> None:
    client = _client_answering_with(_TOPIC_CREATED, monkeypatch=monkeypatch)

    topic = await client.create_forum_topic(
        chat_id=-1000000000001,
        name="Topic",
    )

    assert (topic.id, topic.name) == (1, "Topic")


@pytest.mark.parametrize(
    "message",
    [
        pytest.param(
            raw.types.Message(
                id=1,
                peer_id=raw.types.PeerChannel(channel_id=1),
                date=1,
                message="",
            ),
            id="plain-message",
        ),
        pytest.param(
            raw.types.MessageService(
                id=1,
                peer_id=raw.types.PeerChannel(channel_id=1),
                date=1,
                action=raw.types.MessageActionTopicEdit(title="Topic"),
            ),
            id="other-service-action",
        ),
    ],
)
async def test_an_answer_without_a_topic_creation_names_what_is_missing(
    message: raw.base.Message,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The topic is read off the service message's action, which only a creation carries.
    client = _client_answering_with(message, monkeypatch=monkeypatch)

    with pytest.raises(ValueError, match="without a topic creation message"):
        await client.create_forum_topic(
            chat_id=-1000000000001,
            name="Topic",
        )
