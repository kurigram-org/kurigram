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

_CHANNEL_ID: Final[int] = 1000000000
_USER_ID: Final[int] = 777000
_DATE: Final[int] = 1755100000
_OWNER_ID: Final[int] = 424242
_BUTTON_URL: Final[str] = "https://example.com"
_EMOJI_TEXT: Final[str] = "😀 250"

_REPLY_CHANNEL: Final[raw.types.Channel] = raw.types.Channel(
    id=555,
    title="News",
    photo=raw.types.ChatPhotoEmpty(),
    date=_DATE,
)

_REPLY_SENDER: Final[raw.types.User] = raw.types.User(
    id=_USER_ID,
    first_name="Alice",
)


def client() -> pyrogram.Client:
    return pyrogram.Client(
        "test",
        api_id=1,
        api_hash="0" * 32,
        in_memory=True,
    )


def monoforum_chat() -> raw.types.Channel:
    return raw.types.Channel(
        id=_CHANNEL_ID,
        title="Direct messages",
        photo=raw.types.ChatPhotoEmpty(),
        date=_DATE,
        broadcast=True,
        monoforum=True,
        access_hash=0,
        usernames=[],
        restriction_reason=[],
    )


def message(
    *,
    id: int = 1,
    saved_peer_id: raw.base.Peer | None = None,
    reply_to_msg_id: int | None = None,
    forum_topic: bool = False,
) -> raw.types.Message:
    return raw.types.Message(
        id=id,
        peer_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        from_id=raw.types.PeerUser(user_id=_USER_ID),
        saved_peer_id=saved_peer_id,
        reply_to=(
            raw.types.MessageReplyHeader(
                reply_to_msg_id=reply_to_msg_id,
                forum_topic=forum_topic,
            )
            if reply_to_msg_id is not None
            else None
        ),
        date=_DATE,
        message="hi",
        entities=[],
        restriction_reason=[],
    )


@pytest.mark.asyncio
async def test_a_direct_message_without_a_topic_parses() -> None:
    parsed = await types.Message._parse(
        client(),
        message(),
        users={},
        chats={_CHANNEL_ID: monoforum_chat()},
    )

    assert parsed.chat.type == enums.ChatType.DIRECT
    assert parsed.direct_messages_topic_id is None
    assert parsed.topic is None


@pytest.mark.asyncio
async def test_a_direct_message_with_a_topic_keeps_its_id() -> None:
    parsed = await types.Message._parse(
        client(),
        message(saved_peer_id=raw.types.PeerUser(user_id=_USER_ID)),
        users={},
        chats={_CHANNEL_ID: monoforum_chat()},
    )

    assert parsed.direct_messages_topic_id == _USER_ID


# The chat is missing from `chats` when Telegram sends an update without the peer it
#  happened in (a "min" or otherwise unresolved peer), so `Message.chat` comes out None.
#  Parsing must still produce a message instead of raising `AttributeError`.


@pytest.mark.asyncio
async def test_a_message_whose_chat_is_missing_parses_without_a_chat() -> None:
    parsed = await types.Message._parse(
        client(),
        message(),
        users={},
        chats={},
    )

    assert parsed.chat is None
    assert parsed.text == "hi"


@pytest.mark.asyncio
async def test_a_reply_whose_chat_is_missing_keeps_the_reply_id() -> None:
    parsed = await types.Message._parse(
        client(),
        message(
            id=2,
            reply_to_msg_id=1,
        ),
        users={},
        chats={},
    )

    assert parsed.chat is None
    assert parsed.reply_to_message_id == 1
    assert parsed.reply_to_message is None


@pytest.mark.asyncio
async def test_a_service_reply_whose_chat_is_missing_parses() -> None:
    service = raw.types.MessageService(
        id=2,
        peer_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        date=_DATE,
        action=raw.types.MessageActionPinMessage(),
        reply_to=raw.types.MessageReplyHeader(reply_to_msg_id=1),
    )

    parsed = await types.Message._parse(
        client(),
        service,
        users={},
        chats={},
    )

    assert parsed.chat is None
    assert parsed.service == enums.MessageServiceType.PINNED_MESSAGE
    assert parsed.reply_to_message_id == 1


@pytest.mark.parametrize(
    ("action", "expected"),
    [
        pytest.param(
            raw.types.MessageActionChannelCreate(title="t"),
            enums.MessageServiceType.CHANNEL_CHAT_CREATED,
            id="channel-create",
        ),
        pytest.param(
            raw.types.MessageActionPaidMessagesPrice(stars=5),
            enums.MessageServiceType.PAID_MESSAGES_PRICE_CHANGED,
            id="paid-messages-price",
        ),
    ],
)
@pytest.mark.asyncio
async def test_a_service_action_reading_the_chat_type_falls_back_without_a_chat(
    action: raw.base.MessageAction,
    *,
    expected: enums.MessageServiceType,
) -> None:
    service = raw.types.MessageService(
        id=2,
        peer_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        date=_DATE,
        action=action,
    )

    parsed = await types.Message._parse(
        client(),
        service,
        users={},
        chats={},
    )

    assert parsed.chat is None
    assert parsed.service == expected


@pytest.mark.asyncio
async def test_an_ephemeral_message_whose_chat_is_missing_parses_without_a_chat() -> None:
    ephemeral = raw.types.EphemeralMessage(
        id=3,
        from_id=raw.types.PeerUser(user_id=_USER_ID),
        receiver_id=1,
        date=_DATE,
        message="hi",
    )

    parsed = await types.Message._parse(
        client(),
        ephemeral,
        users={},
        chats={},
    )

    assert parsed.chat is None
    assert parsed.text == "hi"


@pytest.mark.asyncio
async def test_a_topic_message_whose_chat_is_missing_keeps_its_topic() -> None:
    topic_id: int = 5
    topic = raw.types.ForumTopic(
        id=topic_id,
        date=_DATE,
        peer=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        title="t",
        icon_color=0,
        top_message=topic_id,
        read_inbox_max_id=0,
        read_outbox_max_id=0,
        unread_count=0,
        unread_mentions_count=0,
        unread_reactions_count=0,
        unread_poll_votes_count=0,
        from_id=raw.types.PeerUser(user_id=_USER_ID),
        notify_settings=raw.types.PeerNotifySettings(),
    )

    parsed = await types.Message._parse(
        client(),
        message(
            id=6,
            reply_to_msg_id=topic_id,
            forum_topic=True,
        ),
        users={},
        chats={},
        topics={topic_id: topic},
    )

    assert parsed.chat is None
    assert parsed.topic is not None
    assert parsed.topic.id == topic_id


@pytest.mark.asyncio
async def test_a_reply_in_a_known_chat_is_still_taken_from_the_message_cache() -> None:
    shared_client = client()
    chats = {_CHANNEL_ID: monoforum_chat()}

    await types.Message._parse(
        shared_client,
        message(id=1),
        users={},
        chats=chats,
    )

    parsed = await types.Message._parse(
        shared_client,
        message(
            id=2,
            reply_to_msg_id=1,
        ),
        users={},
        chats=chats,
    )

    assert parsed.reply_to_message is not None
    assert parsed.reply_to_message.id == 1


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


@pytest.mark.asyncio
async def test_a_basic_group_message_sent_as_a_channel_names_the_channel() -> None:
    group_id: int = 5
    group = raw.types.Chat(
        id=group_id,
        title="Group",
        photo=raw.types.ChatPhotoEmpty(),
        participants_count=2,
        date=_DATE,
        version=1,
    )

    raw_message = raw.types.Message(
        id=1,
        peer_id=raw.types.PeerChat(chat_id=group_id),
        from_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        date=_DATE,
        message="hi",
        entities=[],
        restriction_reason=[],
    )

    channel = monoforum_chat()
    channel.monoforum = False

    parsed = await types.Message._parse(
        client(),
        raw_message,
        users={},
        chats={group_id: group, _CHANNEL_ID: channel},
    )

    assert (parsed.chat.type, parsed.sender_chat.type) == (
        enums.ChatType.GROUP,
        enums.ChatType.CHANNEL,
    )


@pytest.mark.asyncio
async def test_an_unknown_user_sender_is_not_taken_for_the_group() -> None:
    # The sender's id was looked up in the map picked by the group's own peer
    #  type, so a user with the same id as the group named the group as the sender.
    group_id: int = 5
    group = raw.types.Chat(
        id=group_id,
        title="Group",
        photo=raw.types.ChatPhotoEmpty(),
        participants_count=2,
        date=_DATE,
        version=1,
    )

    raw_message = raw.types.Message(
        id=1,
        peer_id=raw.types.PeerChat(chat_id=group_id),
        from_id=raw.types.PeerUser(user_id=group_id),
        date=_DATE,
        message="hi",
        entities=[],
        restriction_reason=[],
    )

    parsed = await types.Message._parse(
        client(),
        raw_message,
        users={},
        chats={group_id: group},
    )

    assert (parsed.chat.type, parsed.sender_chat) == (enums.ChatType.GROUP, None)


def broadcast_channel() -> raw.types.Channel:
    channel = monoforum_chat()
    channel.monoforum = False

    return channel


def raw_message_of_kind(
    kind: str,
    *,
    from_id: raw.base.Peer | None,
) -> raw.types.Message | raw.types.MessageService | raw.types.EphemeralMessage:
    peer_id = raw.types.PeerChannel(channel_id=_CHANNEL_ID)

    if kind == "message":
        return raw.types.Message(
            id=1,
            peer_id=peer_id,
            from_id=from_id,
            date=_DATE,
            message="hi",
            entities=[],
            restriction_reason=[],
        )

    if kind == "service":
        return raw.types.MessageService(
            id=1,
            peer_id=peer_id,
            from_id=from_id,
            date=_DATE,
            action=raw.types.MessageActionChatEditTitle(title="Channel"),
        )

    # An ephemeral message always names its sender.
    return raw.types.EphemeralMessage(
        id=1,
        from_id=from_id or peer_id,
        peer_id=peer_id,
        receiver_id=_USER_ID,
        date=_DATE,
        message="hi",
    )


@pytest.mark.parametrize("kind", ["message", "service", "ephemeral"])
@pytest.mark.parametrize(
    ("from_id", "expected"),
    [
        pytest.param(None, (None, enums.ChatType.CHANNEL), id="channel"),
        pytest.param(
            raw.types.PeerUser(user_id=_CHANNEL_ID),
            (_CHANNEL_ID, None),
            id="user",
        ),
    ],
)
@pytest.mark.asyncio
async def test_the_sender_is_looked_up_by_its_own_peer_type(
    kind: str,
    *,
    from_id: raw.base.Peer | None,
    expected: tuple[int | None, enums.ChatType | None],
) -> None:
    # User and channel ids overlap, so a lookup by raw id alone took a channel for the user.
    user = raw.types.User(
        id=_CHANNEL_ID,
        first_name="User",
        access_hash=0,
    )

    parsed = await types.Message._parse(
        client(),
        raw_message_of_kind(kind, from_id=from_id),
        users={_CHANNEL_ID: user},
        chats={_CHANNEL_ID: broadcast_channel()},
    )

    assert (
        parsed.from_user.id if parsed.from_user else None,
        parsed.sender_chat.type if parsed.sender_chat else None,
    ) == expected


@pytest.mark.parametrize(
    "kind",
    [
        pytest.param("message", id="message"),
        pytest.param("service", id="service"),
        pytest.param("ephemeral", id="ephemeral"),
    ],
)
@pytest.mark.asyncio
async def test_the_chat_is_the_peer_and_not_the_sender(kind: str) -> None:
    user = raw.types.User(
        id=_USER_ID,
        first_name="User",
        access_hash=0,
    )

    parsed = await types.Message._parse(
        client(),
        raw_message_of_kind(kind, from_id=raw.types.PeerUser(user_id=_USER_ID)),
        users={_USER_ID: user},
        chats={_CHANNEL_ID: broadcast_channel()},
    )

    assert parsed.chat.type == enums.ChatType.CHANNEL


@pytest.mark.parametrize(
    "kind",
    [
        pytest.param("message", id="message"),
        pytest.param("service", id="service"),
        pytest.param("ephemeral", id="ephemeral"),
    ],
)
@pytest.mark.asyncio
async def test_a_sender_answered_as_user_empty_is_left_out(kind: str) -> None:
    # Telegram answers `userEmpty` for a sender with no user behind it.
    #  The id differs from `_USER_ID`, which an ephemeral message names as its receiver.
    sender_id: int = _USER_ID + 1

    parsed = await types.Message._parse(
        client(),
        raw_message_of_kind(kind, from_id=raw.types.PeerUser(user_id=sender_id)),
        users={sender_id: raw.types.UserEmpty(id=sender_id)},
        chats={_CHANNEL_ID: broadcast_channel()},
    )

    assert (parsed.chat.type, parsed.from_user, parsed.sender_chat) == (
        enums.ChatType.CHANNEL,
        None,
        None,
    )


def raw_private_message_of_kind(
    kind: str,
    *,
    sender_id: int,
    peer_id: int,
) -> raw.types.MessageService | raw.types.EphemeralMessage:
    if kind == "service":
        return raw.types.MessageService(
            id=1,
            peer_id=raw.types.PeerUser(user_id=peer_id),
            from_id=raw.types.PeerUser(user_id=sender_id),
            date=_DATE,
            action=raw.types.MessageActionGramTransfer(
                transaction_id="tx",
                peer_address="address",
                amount=1,
            ),
        )

    return raw.types.EphemeralMessage(
        id=1,
        from_id=raw.types.PeerUser(user_id=sender_id),
        peer_id=raw.types.PeerUser(user_id=peer_id),
        receiver_id=sender_id,
        date=_DATE,
        message="hi",
    )


@pytest.mark.parametrize(
    "kind",
    [
        pytest.param("service", id="ton-wallet-transfer"),
        pytest.param("ephemeral", id="ephemeral-receiver"),
    ],
)
@pytest.mark.asyncio
async def test_a_user_fetched_as_user_empty_is_left_out_of_every_field(
    kind: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # The sender is missing from `users`, so the parser asks `users.getUsers`, which answers
    #  `userEmpty` for it. Fields other than the sender read that entry too.
    sender_id: int = _USER_ID + 1
    peer = raw.types.User(
        id=_USER_ID,
        first_name="User",
        access_hash=0,
    )

    app = client()

    async def resolve_peer(peer_id: int) -> raw.types.InputPeerUser:
        return raw.types.InputPeerUser(
            user_id=peer_id,
            access_hash=0,
        )

    async def invoke(query: raw.functions.users.GetUsers) -> list[raw.base.User]:
        return [raw.types.UserEmpty(id=sender_id), peer]

    monkeypatch.setattr(app, "resolve_peer", resolve_peer)
    monkeypatch.setattr(app, "invoke", invoke)

    parsed = await types.Message._parse(
        app,
        raw_private_message_of_kind(
            kind,
            sender_id=sender_id,
            peer_id=_USER_ID,
        ),
        users={_USER_ID: peer},
        chats={},
    )

    other = parsed.ton_wallet_transfer.sender if kind == "service" else parsed.receiver_user
    assert (parsed.chat.id, parsed.from_user, other) == (_USER_ID, None, None)


@pytest.mark.parametrize(
    ("via", "expected"),
    [
        pytest.param(raw.types.PeerUser(user_id=_CHANNEL_ID), (_CHANNEL_ID, None), id="user"),
        pytest.param(
            raw.types.PeerChannel(channel_id=_CHANNEL_ID),
            (None, enums.ChatType.CHANNEL),
            id="channel",
        ),
    ],
)
@pytest.mark.asyncio
async def test_the_guest_bot_caller_is_looked_up_by_its_own_peer_type(
    *,
    via: raw.base.Peer,
    expected: tuple[int | None, enums.ChatType | None],
) -> None:
    # The caller's raw id was read from both maps, so a user sharing it with a channel
    #  named the channel as the calling chat too, and the other way round.
    user = raw.types.User(
        id=_CHANNEL_ID,
        first_name="User",
        access_hash=0,
    )

    raw_message = raw.types.Message(
        id=1,
        peer_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        date=_DATE,
        message="hi",
        entities=[],
        restriction_reason=[],
        guestchat_via_from=via,
    )

    parsed = await types.Message._parse(
        client(),
        raw_message,
        users={_CHANNEL_ID: user},
        chats={_CHANNEL_ID: broadcast_channel()},
    )

    assert (
        parsed.guest_bot_caller_user.id if parsed.guest_bot_caller_user else None,
        parsed.guest_bot_caller_chat.type if parsed.guest_bot_caller_chat else None,
    ) == expected


@pytest.mark.parametrize(
    "raw_message",
    [
        pytest.param(
            raw.types.Message(
                id=1,
                peer_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
                date=_DATE,
                message="see https://example.com/page",
                entities=[],
                restriction_reason=[],
                invert_media=True,
            ),
            id="message",
        ),
        pytest.param(
            raw.types.EphemeralMessage(
                id=1,
                from_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
                peer_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
                receiver_id=_USER_ID,
                date=_DATE,
                message="see https://example.com/page",
            ),
            id="ephemeral",
        ),
    ],
)
@pytest.mark.asyncio
async def test_a_url_without_a_preview_gives_disabled_preview_options(
    raw_message: raw.types.Message | raw.types.EphemeralMessage,
) -> None:
    # `LinkPreviewOptions._parse` maps only a web page, so the message parser builds
    #  the disabled options for a URL Telegram sent no preview for.
    parsed = await types.Message._parse(
        client(),
        raw_message,
        users={},
        chats={_CHANNEL_ID: broadcast_channel()},
    )

    options = parsed.link_preview_options
    assert (options.is_disabled, options.url, options.show_above_text) == (
        True,
        "https://example.com/page",
        True if isinstance(raw_message, raw.types.Message) else None,
    )


@pytest.mark.parametrize(
    ("forward_header", "expected"),
    [
        pytest.param(
            raw.types.MessageFwdHeader(
                date=_DATE,
                imported=True,
                post_author="Importer",
            ),
            (types.MessageOriginImport, "Importer"),
            id="imported",
        ),
        pytest.param(raw.types.MessageFwdHeader(date=_DATE), None, id="no-origin"),
    ],
)
@pytest.mark.asyncio
async def test_a_forward_origin_is_parsed_only_for_a_header_naming_one(
    *,
    forward_header: raw.types.MessageFwdHeader,
    expected: tuple[type[types.MessageOrigin], str] | None,
) -> None:
    # `MessageOrigin._parse` falls through to an import, so the caller passes only a
    #  header with a sender, a sender name or the import flag.
    raw_message = raw.types.Message(
        id=1,
        peer_id=raw.types.PeerChannel(channel_id=_CHANNEL_ID),
        date=_DATE,
        message="hi",
        entities=[],
        restriction_reason=[],
        fwd_from=forward_header,
    )

    parsed = await types.Message._parse(
        client(),
        raw_message,
        users={},
        chats={_CHANNEL_ID: broadcast_channel()},
    )

    origin = parsed.forward_origin
    assert ((type(origin), origin.sender_user_name) if origin is not None else None) == expected


def _reply_to_the_channel(reply_to: raw.types.MessageReplyHeader) -> raw.types.Message:
    return raw.types.Message(
        id=10,
        peer_id=raw.types.PeerUser(user_id=_USER_ID),
        date=_DATE,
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
            date=_DATE,
            from_name="hidden",
        ),
    )

    parsed = await types.Message._parse(
        scripted_client,
        _reply_to_the_channel(header),
        users={_USER_ID: _REPLY_SENDER},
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
        date=_DATE,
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
        users={_USER_ID: _REPLY_SENDER},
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
        peer_id=raw.types.PeerUser(user_id=_USER_ID),
        date=_DATE,
        action=action,
        reply_to=raw.types.MessageReplyHeader(
            reply_to_peer_id=raw.types.PeerUser(user_id=_USER_ID),
        ),
    )

    parsed = await types.Message._parse(
        scripted_client,
        message,
        users={_USER_ID: _REPLY_SENDER},
        chats={},
    )

    assert parsed.service == service
    assert telegram.queries == []


async def test_a_bot_invite_grants_write_access_naming_the_inviter() -> None:
    action = raw.types.MessageActionBotInvite(inviter_id=_OWNER_ID)
    service_message = raw.types.MessageService(
        id=1,
        peer_id=raw.types.PeerUser(user_id=_USER_ID),
        date=_DATE,
        action=action,
    )

    chat_partner = raw.types.User(
        id=_USER_ID,
        first_name="Partner",
    )

    owner = raw.types.User(
        id=_OWNER_ID,
        first_name="Owner",
    )

    parsed = await types.Message._parse(
        client(),
        service_message,
        {_USER_ID: chat_partner, _OWNER_ID: owner},
        {},
        replies=0,
    )

    assert (parsed.service, parsed.write_access_allowed.inviter.id) == (
        enums.MessageServiceType.WRITE_ACCESS_ALLOWED,
        _OWNER_ID,
    )


async def test_a_bot_allowed_from_the_attachment_menu_grants_write_access() -> None:
    service_message = raw.types.MessageService(
        id=1,
        peer_id=raw.types.PeerUser(user_id=_USER_ID),
        date=_DATE,
        action=raw.types.MessageActionBotAllowed(attach_menu=True),
    )

    parsed = await types.Message._parse(
        client(),
        service_message,
        {},
        {},
        replies=0,
    )

    assert (parsed.service, parsed.write_access_allowed.from_attachment_menu) == (
        enums.MessageServiceType.WRITE_ACCESS_ALLOWED,
        True,
    )
