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
from pyrogram import enums, raw, types
from pyrogram.types.messages_and_media.message import Str

if TYPE_CHECKING:
    from tests.unit.conftest import TelegramDouble

CHANNEL_ID = 1000000000
USER_ID = 777000
DATE = 1755100000
_BUTTON_URL: Final[str] = "https://example.com"

_REPLY_CHANNEL: Final[raw.types.Channel] = raw.types.Channel(
    id=555,
    title="News",
    photo=raw.types.ChatPhotoEmpty(),
    date=DATE,
)

_REPLY_SENDER: Final[raw.types.User] = raw.types.User(
    id=USER_ID,
    first_name="Alice",
)


def client():
    return pyrogram.Client("test", api_id=1, api_hash="0" * 32, in_memory=True)


def monoforum_chat():
    return raw.types.Channel(
        id=CHANNEL_ID,
        title="Direct messages",
        photo=raw.types.ChatPhotoEmpty(),
        date=DATE,
        broadcast=True,
        monoforum=True,
        access_hash=0,
        usernames=[],
        restriction_reason=[],
    )


def message(*, saved_peer_id=None):
    return raw.types.Message(
        id=1,
        peer_id=raw.types.PeerChannel(channel_id=CHANNEL_ID),
        from_id=raw.types.PeerUser(user_id=USER_ID),
        saved_peer_id=saved_peer_id,
        date=DATE,
        message="hi",
        entities=[],
        restriction_reason=[],
    )


@pytest.mark.asyncio
async def test_a_direct_message_without_a_topic_parses():
    parsed = await types.Message._parse(
        client(), message(), users={}, chats={CHANNEL_ID: monoforum_chat()}
    )

    assert parsed.chat.type == enums.ChatType.DIRECT
    assert parsed.direct_messages_topic_id is None
    assert parsed.topic is None


@pytest.mark.asyncio
async def test_a_direct_message_with_a_topic_keeps_its_id():
    parsed = await types.Message._parse(
        client(),
        message(saved_peer_id=raw.types.PeerUser(user_id=USER_ID)),
        users={},
        chats={CHANNEL_ID: monoforum_chat()},
    )

    assert parsed.direct_messages_topic_id == USER_ID


def message_with_url_button(label: str) -> types.Message:
    keyboard = types.InlineKeyboardMarkup(
        [[types.InlineKeyboardButton(label, url=_BUTTON_URL)]],
    )

    return types.Message(
        id=1,
        reply_markup=keyboard,
    )


@pytest.mark.asyncio
async def test_a_button_is_found_by_its_label() -> None:
    keyboard_message = message_with_url_button("Open")

    assert await keyboard_message.click("Open") == _BUTTON_URL


@pytest.mark.asyncio
async def test_an_unknown_button_label_names_the_label() -> None:
    keyboard_message = message_with_url_button("Open")

    with pytest.raises(ValueError, match="The button with label 'Close' doesn't exist"):
        await keyboard_message.click("Close")


@pytest.mark.asyncio
async def test_an_unknown_button_index_names_the_index() -> None:
    keyboard_message = message_with_url_button("Open")

    with pytest.raises(ValueError, match="The button at index 9 doesn't exist"):
        await keyboard_message.click(9)


_EMOJI_TEXT: Final[str] = "😀 250"


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        pytest.param(0, "😀", id="leading-half"),
        pytest.param(1, "😀", id="trailing-half"),
        pytest.param(2, " ", id="after-the-pair"),
        pytest.param(-1, "0", id="from-the-end"),
    ],
)
def test_an_index_inside_a_surrogate_pair_gives_the_whole_code_point(
    item: int,
    *,
    expected: str,
) -> None:
    assert Str(_EMOJI_TEXT)[item] == expected


@pytest.mark.parametrize(
    ("item", "expected"),
    [
        pytest.param(slice(0, 1), "😀", id="leading-half-only"),
        pytest.param(slice(1, 2), "😀", id="trailing-half-only"),
        pytest.param(slice(0, 2), "😀", id="the-whole-pair"),
        pytest.param(slice(1, 3), "😀 ", id="opening-inside-the-pair"),
        pytest.param(slice(2, None), " 250", id="past-the-pair"),
        pytest.param(slice(None, None, -1), "052 😀", id="reversed"),
    ],
)
def test_a_slice_cutting_a_surrogate_pair_widens_to_the_whole_code_point(
    item: slice,
    *,
    expected: str,
) -> None:
    assert Str(_EMOJI_TEXT)[item] == expected


def test_an_entity_offset_still_indexes_the_text_that_entity_marks() -> None:
    entity = types.MessageEntity(
        type=enums.MessageEntityType.BOLD,
        offset=3,
        length=4,
    )
    text = Str("😀 bold").init([entity])

    assert text[entity.offset : entity.offset + entity.length] == "bold"


def _reply_to_the_channel(reply_to: raw.types.MessageReplyHeader) -> raw.types.Message:
    return raw.types.Message(
        id=10,
        peer_id=raw.types.PeerUser(user_id=USER_ID),
        date=DATE,
        message="hi",
        reply_to=reply_to,
    )


@pytest.mark.asyncio
async def test_a_reply_to_another_chat_without_a_message_id_keeps_only_its_origin(
    scripted_client: pyrogram.Client,
    telegram: TelegramDouble,
) -> None:
    # Telegram omits `reply_to_msg_id` (optional in `messageReplyHeader`) when the
    #  replied message is hidden, for example a reply to a channel the user cannot read.
    header = raw.types.MessageReplyHeader(
        reply_to_peer_id=raw.types.PeerChannel(channel_id=_REPLY_CHANNEL.id),
        reply_from=raw.types.MessageFwdHeader(
            date=DATE,
            from_name="hidden",
        ),
    )

    parsed = await types.Message._parse(
        scripted_client,
        _reply_to_the_channel(header),
        users={USER_ID: _REPLY_SENDER},
        chats={},
    )

    assert parsed.reply_to_message is None
    assert parsed.external_reply is not None
    assert telegram.queries == []


@pytest.mark.asyncio
async def test_a_reply_to_another_chat_is_fetched_from_that_chat(
    scripted_client: pyrogram.Client,
    telegram: TelegramDouble,
) -> None:
    replied = raw.types.Message(
        id=5,
        peer_id=raw.types.PeerChannel(channel_id=_REPLY_CHANNEL.id),
        date=DATE,
        message="news",
    )

    telegram.answer = raw.types.messages.Messages(
        messages=[replied],
        chats=[_REPLY_CHANNEL],
        users=[],
        topics=[],
    )

    header = raw.types.MessageReplyHeader(
        reply_to_peer_id=raw.types.PeerChannel(channel_id=_REPLY_CHANNEL.id),
        reply_to_msg_id=5,
    )

    parsed = await types.Message._parse(
        scripted_client,
        _reply_to_the_channel(header),
        users={USER_ID: _REPLY_SENDER},
        chats={},
    )

    assert parsed.reply_to_message is not None
    assert parsed.reply_to_message.id == 5


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("action", "service"),
    [
        pytest.param(
            raw.types.MessageActionSuggestedPostApproval(),
            enums.MessageServiceType.SUGGESTED_POST_APPROVED,
            id="approved",
        ),
        pytest.param(
            raw.types.MessageActionSuggestedPostApproval(rejected=True),
            enums.MessageServiceType.SUGGESTED_POST_DECLINED,
            id="declined",
        ),
        pytest.param(
            raw.types.MessageActionSuggestedPostApproval(balance_too_low=True),
            enums.MessageServiceType.SUGGESTED_POST_APPROVAL_FAILED,
            id="approval-failed",
        ),
        pytest.param(
            raw.types.MessageActionSuggestedPostSuccess(
                price=raw.types.StarsAmount(
                    amount=1,
                    nanos=0,
                ),
            ),
            enums.MessageServiceType.SUGGESTED_POST_PAID,
            id="paid",
        ),
        pytest.param(
            raw.types.MessageActionSuggestedPostRefund(),
            enums.MessageServiceType.SUGGESTED_POST_REFUNDED,
            id="refunded",
        ),
    ],
)
async def test_a_suggested_post_without_a_message_id_fetches_nothing(
    scripted_client: pyrogram.Client,
    telegram: TelegramDouble,
    action: raw.base.MessageAction,
    service: enums.MessageServiceType,
) -> None:
    message = raw.types.MessageService(
        id=10,
        peer_id=raw.types.PeerUser(user_id=USER_ID),
        date=DATE,
        action=action,
        reply_to=raw.types.MessageReplyHeader(
            reply_to_peer_id=raw.types.PeerUser(user_id=USER_ID),
        ),
    )

    parsed = await types.Message._parse(
        scripted_client,
        message,
        users={USER_ID: _REPLY_SENDER},
        chats={},
    )

    assert parsed.service == service
    assert telegram.queries == []
