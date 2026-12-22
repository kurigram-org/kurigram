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

from typing import Final, Protocol

import pytest

import pyrogram
from pyrogram import enums, raw, types
from pyrogram.errors import EmptyObjectError

_USER_ID: Final[int] = 777000
_CHANNEL_ID: Final[int] = 2


class _KindParser(Protocol):
    async def __call__(
        self,
        client: pyrogram.Client,
        empty: raw.types.UserEmpty | raw.types.ChatEmpty,
        /,
    ) -> types.Chat: ...


@pytest.mark.asyncio
async def test_an_ephemeral_message_without_a_peer_takes_its_chat_from_the_sender() -> None:
    client = pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )
    sender = raw.types.User(
        id=_USER_ID,
        first_name="Sender",
        access_hash=0,
    )

    # `peer_id` is optional on `ephemeralMessage`; the user id used to be looked up in
    #  `chats`, so the chat came back `None`.
    message = raw.types.EphemeralMessage(
        id=1,
        from_id=raw.types.PeerUser(user_id=_USER_ID),
        receiver_id=1,
        date=0,
        message="hi",
    )

    raw_chat = types.Chat._find_message_chat(
        message,
        users={_USER_ID: sender},
        chats={},
        is_chat=True,
    )

    assert raw_chat is not None
    chat = await types.Chat._parse_chat(client, raw_chat)

    assert chat is not None
    assert (chat.id, chat.type) == (_USER_ID, enums.ChatType.PRIVATE)


@pytest.mark.asyncio
async def test_a_sender_of_another_peer_kind_than_the_chat_is_looked_up_as_its_own_kind() -> None:
    client = pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )
    channel = raw.types.Channel(
        id=_CHANNEL_ID,
        title="Sender channel",
        photo=raw.types.ChatPhotoEmpty(),
        date=0,
        access_hash=0,
        usernames=[],
        restriction_reason=[],
    )

    # A channel posting in a basic group: the channel id was looked up as a basic group,
    #  which raised `AttributeError: 'Channel' object has no attribute 'deactivated'`.
    message = raw.types.Message(
        id=1,
        peer_id=raw.types.PeerChat(chat_id=1),
        from_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        date=0,
        message="hi",
    )

    raw_chat = types.Chat._find_message_chat(
        message,
        users={},
        chats={_CHANNEL_ID: channel},
        is_chat=False,
    )

    assert raw_chat is not None
    chat = await types.Chat._parse_chat(client, raw_chat)

    assert chat is not None
    assert (chat.id, chat.type) == (-1000000000000 - _CHANNEL_ID, enums.ChatType.CHANNEL)


@pytest.mark.asyncio
async def test_parse_chat_raises_on_chat_empty() -> None:
    with pytest.raises(EmptyObjectError, match="ChatEmpty"):
        await types.Chat._parse_chat(None, raw.types.ChatEmpty(id=7))


@pytest.mark.parametrize(
    ("parse", "empty"),
    [
        pytest.param(types.Chat._parse_user_chat, raw.types.UserEmpty(id=5), id="user"),
        pytest.param(types.Chat._parse_chat_chat, raw.types.ChatEmpty(id=5), id="chat"),
    ],
)
@pytest.mark.asyncio
async def test_a_kind_parser_raises_on_its_empty_object(
    parse: _KindParser,
    *,
    empty: raw.types.UserEmpty | raw.types.ChatEmpty,
) -> None:
    # Callers reach these parsers directly, past `_parse_chat`; an empty object has none
    #  of the fields they read, so it is refused by name, not by `AttributeError`.
    with pytest.raises(EmptyObjectError, match=type(empty).__name__):
        await parse(_offline_client(), empty)


@pytest.mark.parametrize(
    ("emoji_status", "expected"),
    [
        pytest.param(raw.types.EmojiStatusEmpty(), None, id="empty"),
        pytest.param(raw.types.EmojiStatus(document_id=5), "5", id="custom-emoji"),
    ],
)
@pytest.mark.asyncio
async def test_parse_chat_maps_only_a_full_emoji_status(
    emoji_status: raw.base.EmojiStatus,
    *,
    expected: str | None,
) -> None:
    user = raw.types.User(
        id=7,
        first_name="User 7",
        usernames=[],
        restriction_reason=[],
        emoji_status=emoji_status,
    )

    chat = await types.Chat._parse_chat(None, user)

    assert getattr(chat.emoji_status, "custom_emoji_id", None) == expected


@pytest.mark.parametrize(
    ("emoji_status", "expected"),
    [
        pytest.param(raw.types.EmojiStatusEmpty(), None, id="empty"),
        pytest.param(raw.types.EmojiStatus(document_id=5), "5", id="custom-emoji"),
    ],
)
@pytest.mark.asyncio
async def test_parse_chat_maps_only_a_full_channel_emoji_status(
    emoji_status: raw.base.EmojiStatus,
    *,
    expected: str | None,
) -> None:
    channel = raw.types.Channel(
        id=7,
        title="Channel 7",
        photo=raw.types.ChatPhotoEmpty(),
        date=0,
        broadcast=True,
        access_hash=1,
        usernames=[],
        restriction_reason=[],
        emoji_status=emoji_status,
    )

    chat = await types.Chat._parse_chat(None, channel)

    assert getattr(chat.emoji_status, "custom_emoji_id", None) == expected


def _offline_client() -> pyrogram.Client:
    return pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )


@pytest.mark.asyncio
async def test_get_chat_full_user_without_optional_fields_leaves_them_none() -> None:
    # Every optional field left absent, the way a plain account with no business
    #  profile, birthday or wallpaper comes back.
    full = raw.types.users.UserFull(
        full_user=raw.types.UserFull(
            id=_USER_ID,
            settings=raw.types.PeerSettings(),
            notify_settings=raw.types.PeerNotifySettings(),
            common_chats_count=0,
        ),
        chats=[],
        users=[
            raw.types.User(
                id=_USER_ID,
                first_name="User",
                access_hash=0,
            ),
        ],
    )

    chat = await types.Chat._parse_full(_offline_client(), full)

    fields = (
        "chat_background",
        "business_work_hours",
        "business_location",
        "business_greeting_message",
        "business_away_message",
        "business_intro",
        "birthday",
        "bot_verification",
        "rating",
        "pending_rating",
        "accepted_gift_types",
    )

    assert {field: getattr(chat, field) for field in fields} == dict.fromkeys(fields)


@pytest.mark.asyncio
async def test_get_chat_full_basic_group_without_reactions_leaves_them_none() -> None:
    full = raw.types.messages.ChatFull(
        full_chat=raw.types.ChatFull(
            id=_CHANNEL_ID,
            about="",
            participants=raw.types.ChatParticipantsForbidden(chat_id=_CHANNEL_ID),
            notify_settings=raw.types.PeerNotifySettings(),
            available_reactions=raw.types.ChatReactionsNone(),
        ),
        chats=[
            raw.types.Chat(
                id=_CHANNEL_ID,
                title="Group",
                photo=raw.types.ChatPhotoEmpty(),
                participants_count=1,
                date=0,
                version=1,
            ),
        ],
        users=[],
    )

    chat = await types.Chat._parse_full(_offline_client(), full)

    assert chat.available_reactions is None


@pytest.mark.asyncio
async def test_get_chat_full_channel_without_optional_fields_leaves_them_none() -> None:
    full = raw.types.messages.ChatFull(
        full_chat=raw.types.ChannelFull(
            id=_CHANNEL_ID,
            about="",
            read_inbox_max_id=0,
            read_outbox_max_id=0,
            unread_count=0,
            chat_photo=raw.types.PhotoEmpty(id=0),
            notify_settings=raw.types.PeerNotifySettings(),
            bot_info=[],
            pts=0,
            available_reactions=raw.types.ChatReactionsNone(),
        ),
        chats=[
            raw.types.Channel(
                id=_CHANNEL_ID,
                title="Channel",
                photo=raw.types.ChatPhotoEmpty(),
                date=0,
                access_hash=0,
                usernames=[],
                restriction_reason=[],
            ),
        ],
        users=[],
    )

    chat = await types.Chat._parse_full(_offline_client(), full)

    fields = ("available_reactions", "chat_background", "bot_verification", "guard_bot")
    assert {field: getattr(chat, field) for field in fields} == dict.fromkeys(fields)
