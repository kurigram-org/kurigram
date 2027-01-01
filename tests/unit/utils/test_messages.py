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

from typing import TYPE_CHECKING, Final

import pytest

import pyrogram
from pyrogram import raw, utils
from pyrogram.errors import ChannelInvalid, ChannelPrivate, MessageIdsEmpty, RPCError

if TYPE_CHECKING:
    from pyrogram import Client
    from tests.unit.conftest import TelegramDouble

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


_USER: Final[raw.types.User] = raw.types.User(
    id=7,
    first_name="Alice",
)

_CHANNEL: Final[raw.types.Channel] = raw.types.Channel(
    id=555,
    title="News",
    photo=raw.types.ChatPhotoEmpty(),
    date=0,
)

_PRIVATE_CHAT: Final[raw.types.PeerUser] = raw.types.PeerUser(user_id=_USER.id)


def _message(
    message_id: int,
    *,
    peer_id: raw.base.Peer = _PRIVATE_CHAT,
    message: str = "hi",
    reply_to: raw.base.MessageReplyHeader | None = None,
) -> raw.types.Message:
    return raw.types.Message(
        id=message_id,
        peer_id=peer_id,
        date=0,
        message=message,
        reply_to=reply_to,
    )


def _batch(messages: list[raw.types.Message]) -> raw.types.messages.Messages:
    return raw.types.messages.Messages(
        messages=messages,
        chats=[_CHANNEL],
        users=[_USER],
        topics=[],
    )


@pytest.mark.asyncio
async def test_a_reply_to_another_chat_without_a_message_id_fetches_nothing(
    scripted_client: Client,
    telegram: TelegramDouble,
) -> None:
    # Telegram omits `reply_to_msg_id` (optional in `messageReplyHeader`) when the
    #  replied message is hidden, for example a reply to a channel the user cannot read.
    header = raw.types.MessageReplyHeader(
        reply_to_peer_id=raw.types.PeerChannel(channel_id=_CHANNEL.id),
        reply_from=raw.types.MessageFwdHeader(
            date=0,
            from_name="hidden",
        ),
    )

    parsed = await utils.parse_messages(
        client=scripted_client,
        messages=_batch([_message(10, reply_to=header)]),
    )

    assert [message.id for message in parsed] == [10]
    assert parsed[0].reply_to_message is None
    assert telegram.queries == []


@pytest.mark.asyncio
async def test_a_reply_in_the_same_chat_is_fetched(
    scripted_client: Client,
    telegram: TelegramDouble,
) -> None:
    telegram.answer = _batch([_message(5)])

    parsed = await utils.parse_messages(
        client=scripted_client,
        messages=_batch([_message(10, reply_to=raw.types.MessageReplyHeader(reply_to_msg_id=5))]),
    )

    assert parsed[0].reply_to_message is not None
    assert parsed[0].reply_to_message.id == 5


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [
        pytest.param(ChannelPrivate(), id="channel-private"),
        pytest.param(ChannelInvalid(), id="channel-invalid"),
        pytest.param(MessageIdsEmpty(), id="message-ids-empty"),
    ],
)
async def test_an_unreadable_reply_in_another_chat_leaves_the_rest_of_the_batch(
    scripted_client: Client,
    telegram: TelegramDouble,
    error: RPCError,
) -> None:
    telegram.answer = error

    header = raw.types.MessageReplyHeader(
        reply_to_peer_id=raw.types.PeerChannel(channel_id=_CHANNEL.id),
        reply_to_msg_id=5,
    )

    parsed = await utils.parse_messages(
        client=scripted_client,
        messages=_batch([_message(10, reply_to=header), _message(11)]),
    )

    assert [message.id for message in parsed] == [10, 11]
    assert parsed[0].reply_to_message is None


@pytest.mark.asyncio
async def test_replies_sharing_a_message_id_in_different_chats_go_to_their_own_messages(
    scripted_client: Client,
    telegram: TelegramDouble,
) -> None:
    telegram.answers = {
        raw.functions.channels.GetMessages: _batch(
            [
                _message(
                    5,
                    peer_id=raw.types.PeerChannel(channel_id=_CHANNEL.id),
                    message="from the channel",
                )
            ]
        ),
        raw.functions.messages.GetMessages: _batch([_message(5, message="from the private chat")]),
    }

    reply_in_the_channel = raw.types.MessageReplyHeader(
        reply_to_peer_id=raw.types.PeerChannel(channel_id=_CHANNEL.id),
        reply_to_msg_id=5,
    )

    parsed = await utils.parse_messages(
        client=scripted_client,
        messages=_batch(
            [
                _message(10, reply_to=reply_in_the_channel),
                _message(11, reply_to=raw.types.MessageReplyHeader(reply_to_msg_id=5)),
            ]
        ),
    )

    assert [
        (message.id, message.reply_to_message and message.reply_to_message.text)
        for message in parsed
    ] == [
        (10, "from the channel"),
        (11, "from the private chat"),
    ]


@pytest.mark.asyncio
async def test_replies_in_the_same_chat_go_to_their_own_messages_and_a_missing_one_to_none(
    scripted_client: Client,
    telegram: TelegramDouble,
) -> None:
    # Telegram leaves a deleted message out of its answer, so message 7 never comes back.
    telegram.answer = _batch([_message(5, message="five"), _message(6, message="six")])

    parsed = await utils.parse_messages(
        client=scripted_client,
        messages=_batch(
            [
                _message(10, reply_to=raw.types.MessageReplyHeader(reply_to_msg_id=6)),
                _message(11, reply_to=raw.types.MessageReplyHeader(reply_to_msg_id=5)),
                _message(12, reply_to=raw.types.MessageReplyHeader(reply_to_msg_id=7)),
            ]
        ),
    )

    assert [
        (message.id, message.reply_to_message and message.reply_to_message.text)
        for message in parsed
    ] == [
        (10, "six"),
        (11, "five"),
        (12, None),
    ]
